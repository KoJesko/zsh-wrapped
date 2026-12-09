"""Terminal animation toolkit: colors, easing, a cell canvas, raw-key terminal
control, and stateless ASCII effects (matrix rain, sparkles, fireworks).

Every effect is a pure function of time `t`, so any frame can be rendered at
any moment -- which makes skipping, going back, and transitions trivial.
"""
import math, os, random, select, shutil, signal, sys, termios, tty, unicodedata

import font

# ---------------------------------------------------------------- characters
ASCII = False  # set by --ascii


def glyphs():
    if ASCII:
        return dict(full="#", shade="+", bar="#", parts="", sparkle=".+*", dot="o",
                    tl="+", tr="+", bl="+", br="+", h="-", v="|", crown="*",
                    tree_mid="|-- ", tree_end="`-- ", rain="01<>/\\|=+*")
    return dict(full="█", shade="░", bar="█", parts="▏▎▍▌▋▊▉", sparkle="·+*✦",
                dot="●", tl="╭", tr="╮", bl="╰", br="╯", h="─", v="│", crown="♛",
                tree_mid="├── ", tree_end="└── ", rain="01<>/\\|=+*$#@%&{}[]")


# -------------------------------------------------------------------- colors
TRUECOLOR = os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit")
RESET = "\x1b[0m"
BOLD = "\x1b[1m"

PINK = (255, 70, 160)
LIME = (30, 215, 96)
PURPLE = (150, 95, 255)
ORANGE = (255, 150, 60)
CYAN = (70, 215, 255)
YELLOW = (255, 225, 80)
WHITE = (240, 240, 240)
GRAY = (120, 120, 130)
DARK = (60, 60, 70)

SUNSET = [PINK, ORANGE, YELLOW]
NEON = [PURPLE, PINK, ORANGE]
MINT = [LIME, CYAN, PURPLE]


def fg(rgb, bold=False):
    r, g, b = (max(0, min(255, int(v))) for v in rgb)
    if TRUECOLOR:
        code = f"\x1b[38;2;{r};{g};{b}m"
    else:  # 6x6x6 xterm cube
        code = f"\x1b[38;5;{16 + 36 * round(r / 51) + 6 * round(g / 51) + round(b / 51)}m"
    return code + (BOLD if bold else "")


def lerp(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def gradient(stops, f):
    """Color at position f (wraps around) along a list of RGB stops."""
    f = f % 1.0 * (len(stops) - 1)
    i = min(int(f), len(stops) - 2)
    return lerp(stops[i], stops[i + 1], f - i)


def dim(rgb, k):
    return tuple(v * k for v in rgb)


# -------------------------------------------------------------------- easing
def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def progress(t, start, dur):
    return clamp((t - start) / dur) if dur > 0 else float(t >= start)


def ease_out_cubic(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_out_expo(x):
    x = clamp(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def ease_out_back(x):
    x = clamp(x)
    c1 = 1.70158
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def ease_in_out(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x


def _h(*args):
    """Cheap deterministic hash -> [0, 1)."""
    return random.Random(hash(args)).random()


# -------------------------------------------------------------------- canvas
def _cell_char(c):
    if c in "\t\n\r":
        return " "
    if c == "\ufffd" or not c.isprintable() or unicodedata.combining(c) or unicodedata.east_asian_width(c) in "WF":
        return "?"  # keep every cell exactly one column wide
    return c


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ch = [[" "] * w for _ in range(h)]
        self.st = [[""] * w for _ in range(h)]

    def put(self, x, y, c, style=""):
        # floor(v + .5), not round(): banker's rounding maps 66.5 and 67.5 to
        # 66 and 68, so sprites at half-cell offsets would lose characters
        x, y = math.floor(x + 0.5), math.floor(y + 0.5)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.ch[y][x] = _cell_char(c)
            self.st[y][x] = style

    def get(self, x, y):
        return self.ch[y][x], self.st[y][x]

    def text(self, x, y, s, style=""):
        for i, c in enumerate(s):
            self.put(x + i, y, c, style)

    def ctext(self, y, s, style="", x_off=0):
        s = fit(s, self.w - 2)
        self.text((self.w - len(s)) // 2 + x_off, y, s, style)
        return (self.w - len(s)) // 2 + x_off

    def clear_rect(self, x, y, w, h):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.put(xx, yy, " ")

    def box(self, x, y, w, h, style=""):
        g = glyphs()
        self.text(x, y, g["tl"] + g["h"] * (w - 2) + g["tr"], style)
        for yy in range(y + 1, y + h - 1):
            self.put(x, yy, g["v"], style)
            self.put(x + w - 1, yy, g["v"], style)
        self.text(x, y + h - 1, g["bl"] + g["h"] * (w - 2) + g["br"], style)

    def lines(self):
        out = []
        for y in range(self.h):
            parts, cur = [], None
            for x in range(self.w):
                s = self.st[y][x]
                if s != cur:
                    parts.append(RESET + s)
                    cur = s
                parts.append(self.ch[y][x])
            parts.append(RESET)
            out.append("".join(parts))
        return out


def fit(s, n):
    s = " ".join(s.split())  # flatten multi-line commands / tabs
    return s if len(s) <= n else s[: max(0, n - 1)] + "…" if not ASCII else s[: max(0, n - 3)] + "..."


def typed(s, t, cps=30):
    """Typewriter: the prefix of s visible at time t."""
    return s[: max(0, int(t * cps))]


def blink(t, hz=2.0):
    return (t * hz) % 1 < 0.5


# --------------------------------------------------------------- big letters
DECODE_NOISE = "@#$%&*+=?<>/\\"


def draw_big(cv, y, text, t, stops=NEON, start=0.0, dur=0.8, shimmer=0.08, x=None):
    """Draw text in the 5-row font with a left-to-right 'decode' reveal.

    Falls back to plain bold text if it doesn't fit. Returns rows used.
    """
    g = glyphs()
    rows = font.render(text) if font.supports(text) else None
    width = len(rows[0]) if rows else 0
    if not rows or width > cv.w - 2:
        p = progress(t, start, dur)
        s = fit(text, cv.w - 2)
        shown = s[: int(len(s) * p + 0.999)]
        cv.ctext(y + 2, shown.ljust(len(s)), fg(gradient(stops, 0.3), True))
        return 5
    x0 = (cv.w - width) // 2 if x is None else x
    for ry, row in enumerate(rows):
        for cx, c in enumerate(row):
            if c != "#":
                continue
            reveal = start + dur * (cx / max(1, width)) + _h(cx, ry, text) * 0.15
            px, py = x0 + cx, y + ry
            if t >= reveal:
                col = gradient(stops, cx / max(1, width) * 0.9 + t * shimmer)
                # soft drop shadow, then the glyph on top
                if cv.get(min(px + 1, cv.w - 1), min(py + 1, cv.h - 1))[0] == " ":
                    cv.put(px + 1, py + 1, g["shade"], fg(dim(col, 0.35)))
                cv.put(px, py, g["full"], fg(col, True))
            elif t >= reveal - 0.35:
                n = DECODE_NOISE[int(_h(cx, ry, int(t * 24)) * len(DECODE_NOISE))]
                cv.put(px, py, n, fg(dim(gradient(stops, cx / width), 0.6)))
    return 5


# ----------------------------------------------------------- ambient effects
def matrix_rain(cv, t, color=LIME, density=0.45, brightness=1.0, rows=None):
    g = glyphs()["rain"]
    top, bottom = rows or (0, cv.h)
    span = bottom - top
    for x in range(0, cv.w, 2):
        rnd = random.Random(x * 7919)
        if rnd.random() > density:
            continue
        speed, length, off = rnd.uniform(6, 18), rnd.randint(4, 14), rnd.uniform(0, 60)
        head = (t * speed + off) % (span + length)
        for k in range(length):
            y = int(head) - k
            if 0 <= y < span:
                c = g[int(_h(x, y, int(t * 6 + k)) * len(g))]
                k_dim = (1 - k / length) * brightness
                style = fg(WHITE if k == 0 else dim(color, k_dim), k == 0)
                if k == 0 and brightness < 0.6:
                    style = fg(dim(color, brightness))
                cv.put(x, top + y, c, style)


def sparkles(cv, t, n=40, stops=SUNSET, area=None, seed=1):
    g = glyphs()["sparkle"]
    x0, y0, w, h = area or (0, 0, cv.w, cv.h)
    for i in range(n):
        rnd = random.Random(seed * 10007 + i)
        x, y = x0 + rnd.random() * w, y0 + rnd.random() * h
        phase = math.sin(t * rnd.uniform(1.5, 4) + rnd.random() * 6.28)
        if phase > 0.2:
            c = g[min(len(g) - 1, int((phase - 0.2) / 0.8 * len(g)))]
            cv.put(x, y, c, fg(gradient(stops, rnd.random()), phase > 0.8))


def burst(cv, t, cx, cy, start, n=36, stops=SUNSET, speed=18, life=1.2, seed=7):
    """Radial particle explosion with gravity, starting at time `start`."""
    age = t - start
    if age < 0 or age > life:
        return
    g = glyphs()["sparkle"][::-1]
    for i in range(n):
        rnd = random.Random(seed * 131 + i)
        a = rnd.random() * math.tau
        v = speed * rnd.uniform(0.4, 1.0)
        x = cx + math.cos(a) * v * age * 2.0       # cells are ~2x taller than wide
        y = cy + math.sin(a) * v * age * 0.9 + 6 * age * age
        k = age / life
        c = g[min(len(g) - 1, int(k * len(g)))]
        cv.put(x, y, c, fg(dim(gradient(stops, rnd.random()), 1 - 0.7 * k), k < 0.3))


def fireworks(cv, t, every=0.9, stops_list=(SUNSET, NEON, MINT), seed=3, floor=None):
    """Rockets rise from the bottom and burst; stateless and endlessly looping."""
    floor = cv.h - 1 if floor is None else floor
    k_now = int(t / every)
    for k in range(max(0, k_now - 3), k_now + 1):
        rnd = random.Random(seed * 977 + k)
        launch = k * every + rnd.random() * 0.3
        rise = rnd.uniform(0.6, 0.9)
        x = rnd.uniform(0.1, 0.9) * cv.w
        top = rnd.uniform(0.15, 0.45) * cv.h
        age = t - launch
        if age < 0:
            continue
        stops = stops_list[k % len(stops_list)]
        if age < rise:
            y = floor - (floor - top) * ease_out_cubic(age / rise)
            cv.put(x, y, "|" if ASCII else "╿", fg(YELLOW, True))
            cv.put(x, y + 1, ".", fg(dim(ORANGE, 0.6)))
        else:
            burst(cv, t, x, top, launch + rise, n=30, stops=stops, speed=10,
                  life=1.4, seed=seed * 31 + k)


# ------------------------------------------------------------------ terminal
KEYS_NEXT = {" ", "\r", "\n", "l", "j", "\x1b[C", "\x1b[B", "\x1bOC", "\x1bOB"}
KEYS_PREV = {"h", "k", "\x7f", "\x08", "\x1b[D", "\x1b[A", "\x1bOD", "\x1bOA"}
KEYS_QUIT = {"q", "Q", "\x1b", "\x03"}


class Term:
    """Alternate screen + hidden cursor + cbreak input; restores on exit."""

    def __enter__(self):
        self.fd = sys.stdin.fileno()
        self.saved = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
        self.prev = None
        self._old_winch = signal.signal(signal.SIGWINCH, self._on_resize)
        self.out("\x1b[?1049h\x1b[?25l\x1b[2J")
        return self

    def __exit__(self, *exc):
        signal.signal(signal.SIGWINCH, self._old_winch or signal.SIG_DFL)
        self.out(RESET + "\x1b[?25h\x1b[?1049l")
        termios.tcsetattr(self.fd, termios.TCSADRAIN, self.saved)

    def _on_resize(self, *_):
        self.prev = None  # force a full redraw

    @staticmethod
    def out(s):
        sys.stdout.write(s)
        sys.stdout.flush()

    @staticmethod
    def size():
        s = shutil.get_terminal_size((80, 24))
        return s.columns, s.lines

    def present(self, cv):
        """Write only the rows that changed since the last frame."""
        lines = cv.lines()
        if self.prev is None or len(self.prev) != len(lines):
            self.prev = [None] * len(lines)
            self.out("\x1b[2J")
        buf = [f"\x1b[{y + 1};1H{line}" for y, line in enumerate(lines) if line != self.prev[y]]
        self.prev = lines
        if buf:
            self.out("".join(buf))

    def key(self, timeout):
        """'next' | 'prev' | 'quit' | None after waiting up to timeout seconds."""
        r, _, _ = select.select([self.fd], [], [], max(0.0, timeout))
        if not r:
            return None
        data = os.read(self.fd, 64).decode(errors="ignore")
        if data in KEYS_QUIT:
            return "quit"
        if data in KEYS_NEXT or data[:1] in KEYS_NEXT:
            return "next"
        if data in KEYS_PREV:
            return "prev"
        return "other"
