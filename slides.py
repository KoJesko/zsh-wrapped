"""The animated 'Wrapped' story: one function per slide + the player loop.

A slide is draw(cv, t, S) -> None, where t is seconds since the slide began.
Before `duration` the slide is animating; afterwards it should settle into a
final frame (ambient effects like sparkles may keep moving).
"""
import math, textwrap, time

import anim as A
import font
from anim import fg, typed, progress, ease_out_cubic, draw_big
from persona import ART, persona_for

def sep():
    return " - " if A.ASCII else " · "


DAY_ABBR = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class Slide:
    def __init__(self, draw, duration):
        self.draw, self.duration = draw, duration


# ----------------------------------------------------------------- helpers
def hbar(cv, x, y, length, color):
    """Horizontal bar with 1/8th-cell precision (unicode) or whole cells (ascii)."""
    g = A.glyphs()
    full = int(length)
    cv.text(x, y, g["bar"] * full, fg(color))
    frac = length - full
    if g["parts"] and frac > 0.06:
        cv.put(x + full, y, g["parts"][min(6, int(frac * 7))], fg(color))


def vbars(cv, x0, base, values, height, bw, gap, t, start, stagger, colors, grow=0.8):
    """Vertical bar chart growing upward from row `base`. Returns column x's."""
    vparts = "" if A.ASCII else "▁▂▃▄▅▆▇"
    top = max(values) or 1
    xs = []
    for i, v in enumerate(values):
        x = x0 + i * (bw + gap)
        xs.append(x)
        hgt = v / top * height * ease_out_cubic(progress(t, start + i * stagger, grow))
        full = int(hgt)
        for r in range(full):
            cv.text(x, base - r, A.glyphs()["bar"] * bw, fg(colors[i]))
        frac = hgt - full
        if frac > 0.1:
            c = vparts[min(6, int(frac * 7))] if vparts else "_"
            cv.text(x, base - full, c * bw, fg(colors[i]))
    return xs


def subtitle(cv, y, s, t, start, color=A.WHITE, cps=45, bold=False):
    if t >= start:
        cv.ctext(y, typed(s, t - start, cps).ljust(len(A.fit(s, cv.w - 2))), fg(color, bold))


def mid(cv, block_h):
    return max(1, (cv.h - block_h) // 2)


# ------------------------------------------------------------------ slides
def s_intro(cv, t, S):
    fade = 1 - 0.75 * progress(t, 0.2, 1.6)
    A.matrix_rain(cv, t, brightness=fade)
    title = S.shell.upper()
    y = mid(cv, 14)
    bw = max(font.width(title), font.width("WRAPPED")) + 8
    cv.clear_rect((cv.w - bw) // 2, y - 1, bw, 15)
    draw_big(cv, y, title, t, A.NEON, start=0.4, dur=0.5)
    draw_big(cv, y + 6, "WRAPPED", t, A.SUNSET, start=0.9, dur=0.8)
    if S.first_time and S.last_time:
        sub = f"your terminal, {S.first_time:%b %Y} - {S.last_time:%b %Y}"
    else:
        sub = f"your terminal, all {S.total:,} commands of it"
    subtitle(cv, y + 12, sub, t, 1.9, A.GRAY)


def s_total(cv, t, S):
    y = mid(cv, 12)
    subtitle(cv, y, "Your history holds", t, 0.0, A.GRAY)
    n = int(round(S.total * A.ease_out_expo(progress(t, 0.4, 1.5))))
    if t >= 0.4:
        draw_big(cv, y + 2, f"{n:,}", t, A.MINT, start=0.4, dur=0.01)
    subtitle(cv, y + 8, "commands", t, 1.2, A.WHITE, bold=True)
    A.burst(cv, t, cv.w / 2, y + 4, start=1.9, n=40, stops=A.MINT)
    hours = S.keystrokes / (40 * 5) / 60  # 40 wpm, 5 chars per word
    subtitle(cv, y + 10, f"{S.keystrokes:,} keystrokes{sep()}{S.unique:,} different programs", t, 2.1)
    subtitle(cv, y + 11, f"about {hours:,.1f} hours of pure typing at 40 wpm", t, 2.7, A.GRAY)


def first_duration(S):
    return min(6.0, 1.2 + len(S.first_cmd) / 25 + 1.2)


def s_first(cv, t, S):
    g = A.glyphs()
    bw, bh = min(64, cv.w - 4), 7
    x, y = (cv.w - bw) // 2, mid(cv, bh + 4) + 1
    subtitle(cv, y - 2, "It all started with...", t, 0.0, A.GRAY)
    if t < 0.5:
        return
    grow = min(1.0, A.ease_out_back(progress(t, 0.5, 0.45)))
    h = max(3, round(bh * grow))
    cv.box(x, y, bw, h, fg(A.PURPLE))
    if h < bh:
        return
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cv.put(x + 2 + 2 * i, y + 1, g["dot"], fg(col))
    label = f"~ {S.shell}"
    cv.text(x + (bw - len(label)) // 2, y + 1, label, fg(A.GRAY))
    cv.text(x + 1, y + 2, g["h"] * (bw - 2), fg(A.dim(A.PURPLE, 0.6)))
    cmd = A.fit(S.first_cmd, bw - 8)
    shown = typed(cmd, t - 1.1, 25)
    cv.text(x + 3, y + 4, "$ ", fg(A.LIME, True))
    cv.text(x + 5, y + 4, shown, fg(A.WHITE, True))
    if A.blink(t):
        cv.put(x + 5 + len(shown), y + 4, g["full"], fg(A.WHITE))
    done = 1.1 + len(cmd) / 25 + 0.3
    if S.first_time:
        when = f"on {S.first_time:%A, %B %-d %Y} at {S.first_time:%H:%M}"
    else:
        when = "the very first line in your history file"
    subtitle(cv, y + bh + 1, when, t, done, A.ORANGE)


def top_n(cv):
    return max(3, min(10, cv.h - 8))


def s_top(cv, t, S):
    g = A.glyphs()
    items = S.top_cmds[: top_n(cv)]
    maxc = items[0][1]
    name_w = min(16, max(len(n) for n, _ in items))
    num_w = len(f"{maxc:,}")
    bar_max = max(6, min(46, cv.w - name_w - num_w - 14))
    total_w = 4 + name_w + 2 + bar_max + 2 + num_w + 2
    x0 = max(0, (cv.w - total_w) // 2)
    y0 = mid(cv, len(items) + 2)
    subtitle(cv, y0, "Your top commands", t, 0.0, A.WHITE, bold=True)
    for i, (name, count) in enumerate(items):
        st = 0.4 + 0.18 * i
        if t < st:
            continue
        y = y0 + 2 + i
        p = ease_out_cubic(progress(t, st, 0.9))
        slide_in = round((1 - ease_out_cubic(progress(t, st, 0.35))) * 6)
        col = A.gradient(A.NEON, i / max(1, len(items)))
        cv.text(x0 + slide_in, y, f"{i + 1:>2}.", fg(A.GRAY))
        cv.text(x0 + 4 + slide_in, y, A.fit(name, name_w).ljust(name_w), fg(A.WHITE, i == 0))
        bx = x0 + 4 + name_w + 2
        length = count / maxc * bar_max * p
        hbar(cv, bx, y, length, col)
        cv.text(bx + int(length) + 2, y, f"{int(count * p):,}", fg(col, True))
        if i == 0 and p >= 1:
            cv.put(x0 + 4 + min(len(name), name_w) + 1, y, g["crown"],
                   fg(A.YELLOW, True) if A.blink(t, 1) else fg(A.ORANGE, True))


def top_duration(S):
    return 0.4 + 0.18 * min(10, len(S.top_cmds)) + 0.9


def s_number_one(cv, t, S):
    name, count = S.top_cmds[0]
    y = mid(cv, 10)
    subtitle(cv, y, "Your #1 command was", t, 0.0, A.GRAY)
    draw_big(cv, y + 2, name, t, A.SUNSET, start=0.5, dur=0.7)
    if t > 1.3:  # sparkles orbiting the headline
        sp = A.glyphs()["sparkle"]
        rx = min(cv.w // 2 - 1, font.width(name) // 2 + 6) if font.supports(name) else len(name) // 2 + 6
        for k in range(16):
            a = t * 0.9 + k * math.tau / 16
            px, py = cv.w / 2 + math.cos(a) * rx, y + 4 + math.sin(a) * 4
            if cv.get(int(px) % cv.w, int(py) % cv.h)[0] == " ":
                cv.put(px, py, sp[k % len(sp)], fg(A.gradient(A.SUNSET, k / 16 + t * 0.2)))
    pct = 100 * count / S.total
    subtitle(cv, y + 9, f"{count:,} times{sep()}{pct:.1f}% of everything you typed", t, 1.5)


SUN = [r" \ | / ", r"-- O --", r" / | \ "]
MOON = [r" .-. ", r"(  (  ", r" '-' "]


def s_hours(cv, t, S):
    chart_h = max(4, min(10, cv.h - 16))
    bw = max(1, min(2, (cv.w - 4) // 24 - 1))
    step = bw + 1
    x0 = (cv.w - (24 * step - 1)) // 2
    y0 = mid(cv, 3 + 4 + chart_h + 4)
    subtitle(cv, y0, "When you're at the keyboard", t, 0.0, A.WHITE, bold=True)
    sky, base = y0 + 2, y0 + 6 + chart_h
    colors = [A.gradient(A.MINT if 6 <= h < 19 else A.NEON, h / 24) for h in range(24)]
    colors[S.peak_hour] = A.YELLOW
    vbars(cv, x0, base, S.hourly, chart_h, bw, 1, t, 0.3, 0.03, colors)
    for h in range(0, 24, 3):
        cv.text(x0 + h * step, base + 1, f"{h:02d}", fg(A.GRAY))
    # the sun (or moon) travels along an arc to your peak hour
    hh = S.peak_hour * A.ease_in_out(progress(t, 0.3, 1.8))
    day = 6 <= round(hh) < 19
    art = SUN if day else MOON
    elev = math.sin(math.pi * hh / 24)
    ax = x0 + hh * step + bw / 2 - len(art[0]) / 2
    ay = sky + round((1 - elev) * (4 - len(art)))
    if not day:
        A.sparkles(cv, t, n=14, stops=[A.WHITE, A.CYAN], area=(x0, sky, 24 * step, 4), seed=5)
    for r, line in enumerate(art):
        for c, ch in enumerate(line):
            if ch != " ":
                cv.put(ax + c, ay + r, ch, fg(A.YELLOW if day else (200, 220, 255), True))
    subtitle(cv, base + 3, f"Peak hour: {S.peak_hour:02d}:00{sep()}{S.hourly[S.peak_hour]:,} commands",
             t, 2.2, A.YELLOW, bold=True)
    subtitle(cv, base + 4, f"{S.night_ratio:.0%} of your commands were run between 22:00 and 05:00",
             t, 2.8, A.GRAY)


def s_week(cv, t, S):
    chart_h = max(4, min(9, cv.h - 14))
    bw = max(3, min(7, (cv.w - 8) // 7 - 2))
    gap = 2
    x0 = (cv.w - (7 * (bw + gap) - gap)) // 2
    y0 = mid(cv, chart_h + 7)
    subtitle(cv, y0, "Your week, in commands", t, 0.0, A.WHITE, bold=True)
    base = y0 + 2 + chart_h
    peak = S.weekday.index(max(S.weekday))
    colors = [A.gradient(A.SUNSET, i / 7) for i in range(7)]
    colors[peak] = A.PINK
    xs = vbars(cv, x0, base, S.weekday, chart_h, bw, gap, t, 0.3, 0.08, colors)
    for i, x in enumerate(xs):
        cv.text(x + (bw - 3) // 2, base + 1, DAY_ABBR[i], fg(A.WHITE if i == peak else A.GRAY, i == peak))
    if t > 1.4:
        A.sparkles(cv, t, n=10, area=(xs[peak] - 2, base - chart_h - 2, bw + 4, 3), seed=9)
    subtitle(cv, base + 3, f"{S.peak_weekday}s are your power days", t, 1.5, A.PINK, bold=True)
    if S.busiest_day:
        d, n = S.busiest_day
        subtitle(cv, base + 4, f"Busiest single day: {d:%a %-d %b %Y} with {n:,} commands", t, 2.1, A.GRAY)


def s_places(cv, t, S):
    g = A.glyphs()
    items = S.cd_top[: max(2, min(6, cv.h - 8))]
    path_w = min(40, max(len(p) for p, _ in items))
    x0 = max(1, (cv.w - (len(g["tree_mid"]) + path_w + 8)) // 2)
    y0 = mid(cv, len(items) + 3)
    subtitle(cv, y0, "Places you kept going back to", t, 0.0, A.WHITE, bold=True)
    if t > 0.3:
        cv.text(x0, y0 + 2, "~", fg(A.CYAN, True))
    for i, (path, n) in enumerate(items):
        st = 0.5 + 0.35 * i
        if t < st:
            continue
        y = y0 + 3 + i
        branch = g["tree_end"] if i == len(items) - 1 else g["tree_mid"]
        cv.text(x0, y, branch, fg(A.GRAY))
        p = A.fit(path, path_w)
        shown = typed(p, t - st, 40)
        cv.text(x0 + len(branch), y, shown, fg(A.gradient(A.MINT, i / len(items)), i == 0))
        if len(shown) == len(p):
            cv.text(x0 + len(branch) + path_w + 2, y, f"x{n:,}", fg(A.GRAY))


def facts_for(S):
    out = []
    if S.sudo_count:
        out.append(("sudo", f"You said the magic word {S.sudo_count:,} times"
                    + (f", mostly for {S.top_sudo}" if S.top_sudo else ""), A.PINK))
    if S.streak > 1:
        out.append(("streak", f"{S.streak} days in a row without leaving the terminal", A.ORANGE))
    if S.git_top:
        sub, n = S.git_top[0]
        out.append(("git", f"Favorite git move: git {sub} ({n:,}x)", A.LIME))
    if S.active_days:
        out.append(("days", f"Active on {S.active_days:,} of {S.span_days:,} days", A.CYAN))
    out.append(("longest", f"Longest command: {len(S.longest_cmd):,} characters", A.PURPLE))
    return out


def s_facts(cv, t, S):
    facts = facts_for(S)
    tag_w = max(len(tag) for tag, _, _ in facts) + 2
    text_w = min(cv.w - tag_w - 6, max(len(s) for _, s, _ in facts))
    x0 = max(1, (cv.w - (tag_w + 2 + text_w)) // 2)
    y0 = mid(cv, len(facts) * 2 + 3)
    subtitle(cv, y0, "A few other things we noticed", t, 0.0, A.WHITE, bold=True)
    for i, (tag, s, col) in enumerate(facts):
        st = 0.5 + 0.55 * i
        if t < st:
            continue
        y = y0 + 2 + 2 * i
        pop = round((1 - A.ease_out_back(progress(t, st, 0.3))) * 4)
        cv.text(x0 - pop, y, f" {tag} ".center(tag_w), fg(col, True) + "\x1b[7m")  # reverse-video chip
        cv.text(x0 + tag_w + 2, y, typed(A.fit(s, text_w), t - st - 0.15, 60), fg(A.WHITE))
        if tag == "longest" and t > st + 0.8:
            cv.text(x0 + tag_w + 2, y + 1, typed(A.fit(S.longest_cmd, text_w), t - st - 0.8, 80),
                    fg(A.GRAY))


def facts_duration(S):
    return 0.5 + 0.55 * len(facts_for(S)) + 0.8


def _card(S, w):
    """Render the persona card (front face) into its own canvas."""
    title, tagline, key = persona_for(S)
    art = ART[key]
    lines = textwrap.wrap(tagline, w - 4)[:2]
    h = 2 + len(art) + 1 + 1 + 1 + len(lines) + 1
    card = A.Canvas(w, h)
    card.box(0, 0, w, h, fg(A.PINK))
    y = 1
    for line in art:
        card.text((w - len(line)) // 2, y, line, fg(A.YELLOW))
        y += 1
    y += 1
    tt = A.fit(title, w - 4)
    card.text((w - len(tt)) // 2, y, tt, fg(A.PINK, True))
    y += 2
    for line in lines:
        card.text((w - len(line)) // 2, y, line, fg(A.WHITE))
        y += 1
    return card


def _card_back(w, h):
    back = A.Canvas(w, h)
    back.box(0, 0, w, h, fg(A.PURPLE))
    pat = "/\\" if A.ASCII else "╱╲"
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            back.put(x, y, pat[(x + y) % 2], fg(A.dim(A.PURPLE, 0.55)))
    return back


def s_persona(cv, t, S):
    w = min(46, cv.w - 4)
    front = _card(S, w)
    back = _card_back(w, front.h)
    y0 = mid(cv, front.h + 2)
    subtitle(cv, y0, "Your terminal personality is...", t, 0.0, A.GRAY)
    if t < 0.4:
        return
    f = progress(t, 0.9, 0.9)  # the flip: back shrinks to an edge, front grows out
    face = back if f < 0.5 else front
    scale = 1 - A.ease_in_out(f * 2) if f < 0.5 else ease_out_cubic((f - 0.5) * 2)
    vw = max(1, round(w * scale))
    x0 = (cv.w - vw) // 2
    for dx in range(vw):
        sx = min(w - 1, int(dx * w / vw))
        for y in range(face.h):
            c, st = face.get(sx, y)
            cv.put(x0 + dx, y0 + 2 + y, c, st)
    if f >= 1:
        A.sparkles(cv, t, n=26, area=((cv.w - w) // 2 - 4, y0 + 1, w + 8, front.h + 2), seed=11)
        # re-draw the card over the sparkles so they only twinkle around it
        for y in range(front.h):
            for x in range(w):
                c, st = front.get(x, y)
                cv.put((cv.w - w) // 2 + x, y0 + 2 + y, c, st)


def s_outro(cv, t, S):
    A.fireworks(cv, t)
    y = mid(cv, 10)
    text = "THAT'S A WRAP" if font.width("THAT'S A WRAP") <= cv.w - 4 else "WRAPPED!"
    bw = font.width(text) + 6
    cv.clear_rect((cv.w - bw) // 2, y - 1, bw, 11)
    draw_big(cv, y, text, t, A.NEON, start=0.2, dur=0.8)
    top = S.top_cmds[0][0]
    peak = f"{sep()}peak {S.peak_hour:02d}:00" if S.has_time else ""
    subtitle(cv, y + 7, f"{S.total:,} commands{sep()}#1 {top}{peak}", t, 1.0, A.WHITE)
    subtitle(cv, y + 8, "press space to finish - your summary card will be printed", t, 1.6, A.GRAY)


def build(S):
    slides = [Slide(s_intro, 2.8), Slide(s_total, 3.2),
              Slide(s_first, first_duration(S)), Slide(s_top, top_duration(S)),
              Slide(s_number_one, 2.2)]
    if S.has_time:
        slides += [Slide(s_hours, 3.2), Slide(s_week, 2.6)]
    if S.cd_top:
        slides.append(Slide(s_places, 0.5 + 0.35 * min(6, len(S.cd_top)) + 0.5))
    slides += [Slide(s_facts, facts_duration(S)), Slide(s_persona, 2.0), Slide(s_outro, 2.4)]
    return slides


# ------------------------------------------------------------------ player
TRANSITION = 0.45
MIN_W, MIN_H = 44, 18


def chrome(cv, i, n, t, dur):
    """Story-style progress segments on top, key hints at the bottom."""
    g = A.glyphs()
    seg = max(1, (cv.w - 2 - (n - 1)) // n)
    on, off = ("=", "-") if A.ASCII else ("━", "─")
    for j in range(n):
        x = 1 + j * (seg + 1)
        fill = seg if j < i else round(seg * min(1.0, t / dur)) if j == i else 0
        cv.text(x, 0, on * fill, fg(A.WHITE))
        cv.text(x + fill, 0, off * (seg - fill), fg(A.DARK))
    hint = "space/-> next   <- back   q quit" if A.ASCII else "space/→ next   ← back   q quit"
    cv.ctext(cv.h - 1, hint, fg(A.DARK))


def wipe(old, new, p, forward=True):
    """Diagonal-ish wipe from old to new with a shaded leading edge."""
    band = "#=-" if A.ASCII else "▓▒░"
    edge = A.ease_in_out(p) * (new.w + len(band) + new.h // 2)
    for y in range(new.h):
        for x in range(new.w):
            d = (edge - (x if forward else new.w - 1 - x) - (new.h - y) // 2)
            if d < 0:
                new.ch[y][x], new.st[y][x] = old.ch[y][x], old.st[y][x]
            elif d < len(band):
                new.ch[y][x] = band[int(d)]
                new.st[y][x] = fg(A.gradient(A.NEON, y / new.h))


def play(S, auto=False, fps=30):
    """Run the slideshow. Returns True if the user watched to the end."""
    slides = build(S)
    now = time.monotonic

    def render(i, t, w, h):
        cv = A.Canvas(w, h)
        slides[i].draw(cv, t, S)
        return cv

    with A.Term() as term:
        i, t0, trans = 0, now(), None
        while True:
            frame = now()
            w, h = term.size()
            t = frame - t0
            if w < MIN_W or h < MIN_H:
                cv = A.Canvas(w, h)
                cv.ctext(h // 2, f"make the terminal at least {MIN_W}x{MIN_H} :)", fg(A.PINK, True))
            else:
                cv = render(i, t, w, h)
                if trans:
                    p = (frame - trans[2]) / TRANSITION
                    if p < 1:
                        wipe(render(trans[0], trans[1], w, h), cv, p, trans[3])
                    else:
                        trans = None
                chrome(cv, i, len(slides), t, slides[i].duration)
            term.present(cv)

            key = term.key(1 / fps - (now() - frame))
            dur = slides[i].duration
            if key is None and auto and t > dur + 2.5:
                key = "next"
            if key == "quit":
                return False
            if key == "next":
                if t < dur:
                    t0 = now() - dur          # first press: finish the animation
                elif i == len(slides) - 1:
                    return True
                else:
                    trans = (i, t, now(), True)
                    i, t0 = i + 1, now()
            elif key == "prev" and i > 0:
                trans = (i, t, now(), False)
                i = i - 1
                t0 = now() - slides[i].duration  # show the previous slide settled


# ----------------------------------------------------------------- summary
def summary(S, color=True):
    """A static card printed after the show (or instead of it when piped)."""
    c = (lambda rgb, b=False: fg(rgb, b)) if color else (lambda *_a, **_k: "")
    r = A.RESET if color else ""
    title, tagline, _ = persona_for(S)
    rows = [("commands", f"{S.total:,}"), ("programs", f"{S.unique:,}"),
            ("#1 command", f"{S.top_cmds[0][0]} ({S.top_cmds[0][1]:,}x)")]
    if S.has_time:
        rows += [("peak hour", f"{S.peak_hour:02d}:00"), ("power day", S.peak_weekday),
                 ("best streak", f"{S.streak} day" + ("s" if S.streak != 1 else ""))]
    rows += [("personality", title)]
    kw = max(len(k) for k, _ in rows)
    vw = max(len(v) for _, v in rows)
    inner = max(kw + 3 + vw, len(f" {S.shell} wrapped ") + 4) + 2
    g = A.glyphs()
    head = f" {S.shell} wrapped "
    left = (inner - len(head)) // 2
    out = [c(A.PINK) + g["tl"] + g["h"] * left + c(A.WHITE, True) + head + r
           + c(A.PINK) + g["h"] * (inner - left - len(head)) + g["tr"] + r]
    for k, v in rows:
        body = f" {c(A.GRAY)}{k.ljust(kw)}{r}   {c(A.WHITE, True)}{v}{r}"
        pad = inner - (1 + kw + 3 + len(v))
        out.append(c(A.PINK) + g["v"] + r + body + " " * pad + c(A.PINK) + g["v"] + r)
    out.append(c(A.PINK) + g["bl"] + g["h"] * inner + g["br"] + r)
    return "\n".join(out)
