"""Your terminal personality -- the 'Wrapped' reveal slide.

pick_persona() decides which archetype you get from your stats. The slide
shows the title, the tagline, and the ASCII art named by art_key.
"""
from stats import Stats

ART = {
    "owl": [
        r"  ,_,  ",
        r" (O,O) ",
        r" (   ) ",
        r' -"-"- ',
    ],
    "sun": [
        r"   \ | /   ",
        r" '-. ; .-' ",
        r"-==( O )==-",
        r" .-' ; '-. ",
        r"   / | \   ",
    ],
    "gear": [
        r"   _  _   ",
        r" _| \/ |_ ",
        r"|_  ()  _|",
        r"  |_/\_|  ",
    ],
    "branch": [
        r"  o---o---o  main",
        r"   \         ",
        r"    o---o    feature",
    ],
    "editor": [
        r" ________ ",
        r"| ~      |",
        r"| ~  :wq |",
        r"|________|",
    ],
    "default": [
        r" .------. ",
        r" | >_   | ",
        r" |      | ",
        r" '------' ",
    ],
}

FALLBACK = ("THE TERMINAL DWELLER", "You don't use the shell. You live in it.", "default")


def pick_persona(s: Stats) -> tuple[str, str, str] | None:
    """Return (title, tagline, art_key) for these stats, or None for FALLBACK.

    Useful fields on `s` (see stats.py):
      s.night_ratio / s.morning_ratio  -- share of commands 22-04h / 05-08h
      s.peak_hour, s.peak_weekday      -- None if your shell has no timestamps
      s.top_cmds                       -- [(binary, count), ...] most used first
      s.sudo_count, s.git_count, s.editor_count, s.total, s.unique, s.streak
    art_key must be one of ART's keys.
    """
    # First match wins: rare, distinctive habits come before common ones.
    # Everything is a ratio so short and long histories are judged alike.
    share = lambda n: n / s.total
    top, top_n = s.top_cmds[0]
    if s.has_time and s.night_ratio >= 0.25:
        return ("THE NIGHT OWL", "Your best work happens after everyone else logs off.", "owl")
    if s.has_time and s.morning_ratio >= 0.15:
        return ("THE EARLY BIRD", "Terminal open before the coffee's even done.", "sun")
    if share(s.git_count) >= 0.15:
        return ("THE VERSION CONTROLLER", "Commit early, commit often, rebase fearlessly.", "branch")
    if share(s.editor_count) >= 0.12:
        return ("THE WORDSMITH", "Half your shell time is spent inside an editor.", "editor")
    if share(s.sudo_count) >= 0.12:
        return ("THE SYSADMIN", "With great power comes great sudo.", "gear")
    if s.streak >= 30:
        return ("THE MARATHONER", f"{s.streak} days straight. The terminal is home.", "default")
    if share(top_n) >= 0.25:
        return ("THE ONE-TRICK", f"Why learn other commands when {top} exists?", "default")
    if s.unique / s.total >= 0.3:
        return ("THE EXPLORER", f"{s.unique:,} different programs and counting.", "default")
    return None


def persona_for(s: Stats) -> tuple[str, str, str]:
    p = pick_persona(s)
    if not p or p[2] not in ART:
        return FALLBACK if not p else (p[0], p[1], "default")
    return p
