"""Turn a parsed History into the numbers the slides show."""
import datetime
from collections import Counter
from dataclasses import dataclass, field

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@dataclass
class Stats:
    shell: str
    total: int
    unique: int
    keystrokes: int
    first_cmd: str
    first_time: datetime.datetime | None
    last_time: datetime.datetime | None
    top_cmds: list = field(default_factory=list)     # [(binary, count)]
    has_time: bool = False
    hourly: list = field(default_factory=lambda: [0] * 24)
    weekday: list = field(default_factory=lambda: [0] * 7)  # Monday..Sunday
    peak_hour: int | None = None
    peak_weekday: str | None = None
    night_ratio: float = 0.0      # share of commands between 22:00 and 04:59
    morning_ratio: float = 0.0    # share between 05:00 and 08:59
    busiest_day: tuple | None = None   # (date, count)
    streak: int = 0               # longest run of consecutive active days
    active_days: int = 0
    span_days: int = 0
    longest_cmd: str = ""
    sudo_count: int = 0
    top_sudo: str | None = None
    cd_top: list = field(default_factory=list)
    git_top: list = field(default_factory=list)
    git_count: int = 0
    editor_count: int = 0         # vim / nvim / nano / emacs / hx / code


EDITORS = {"vi", "vim", "nvim", "nano", "emacs", "hx", "helix", "micro", "code", "kate"}


def _longest_streak(days):
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, run), d
    return best


def compute(h) -> Stats:
    c = Counter(h.binaries)
    s = Stats(
        shell=h.shell,
        total=len(h.commands),
        unique=len(c),
        keystrokes=sum(len(x) + 1 for x in h.commands),  # +1 for Enter
        first_cmd=h.commands[0],
        first_time=datetime.datetime.fromtimestamp(h.entries[0][1]) if h.entries[0][1] else None,
        last_time=h.datetimes[-1] if h.datetimes else None,
        top_cmds=c.most_common(12),
        longest_cmd=max(h.commands, key=len),
    )

    sudo = [a.split()[0] for a in h.args_by_cmd.get("sudo", []) if a.split()]
    s.sudo_count = c.get("sudo", 0)
    s.top_sudo = Counter(sudo).most_common(1)[0][0] if sudo else None
    s.cd_top = Counter(h.args_by_cmd.get("cd", [])).most_common(6)
    git = [a.split()[0] for a in h.args_by_cmd.get("git", []) if a.split()]
    s.git_count = c.get("git", 0)
    s.git_top = Counter(git).most_common(5)
    s.editor_count = sum(n for b, n in c.items() if b in EDITORS)

    if h.datetimes:
        s.has_time = True
        for d in h.datetimes:
            s.hourly[d.hour] += 1
            s.weekday[d.weekday()] += 1
        s.peak_hour = max(range(24), key=lambda i: s.hourly[i])
        s.peak_weekday = WEEKDAYS[max(range(7), key=lambda i: s.weekday[i])]
        n = len(h.datetimes)
        s.night_ratio = sum(s.hourly[i] for i in (22, 23, 0, 1, 2, 3, 4)) / n
        s.morning_ratio = sum(s.hourly[i] for i in (5, 6, 7, 8)) / n
        per_day = Counter(d.date() for d in h.datetimes)
        s.busiest_day = per_day.most_common(1)[0]
        s.active_days = len(per_day)
        s.streak = _longest_streak(per_day)
        s.span_days = (max(per_day) - min(per_day)).days + 1
        s.first_time = s.first_time or h.datetimes[0]
    return s
