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
    # TODO(you): decide the personality. Order matters -- the first rule that
    # matches wins, so put the most distinctive archetypes first.
    return None


def persona_for(s: Stats) -> tuple[str, str, str]:
    p = pick_persona(s)
    if not p or p[2] not in ART:
        return FALLBACK if not p else (p[0], p[1], "default")
    return p
