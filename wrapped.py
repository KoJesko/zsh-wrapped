#!/usr/bin/env python3
"""zsh-wrapped: Spotify Wrapped for your shell history, animated in ASCII."""
import argparse
import sys

import parser as history


def main():
    ap = argparse.ArgumentParser(description="Spotify Wrapped for your shell history.")
    ap.add_argument("--shell", choices=["zsh", "bash", "fish", "sh", "ksh"],
                    help="override shell detection")
    ap.add_argument("--file", help="path to a history file")
    ap.add_argument("--auto", action="store_true", help="advance slides automatically")
    ap.add_argument("--ascii", action="store_true", help="plain ASCII only (no block/box glyphs)")
    ap.add_argument("--summary", action="store_true", help="skip the show, just print the card")
    ap.add_argument("--classic", action="store_true", help="the original static printout (classic.py)")
    args = ap.parse_args()

    if args.classic:
        history.configure(args.shell, args.file)
        import classic  # noqa: F401  (runs on import, like the original wrapped.py)
        return

    import anim
    import slides
    from stats import compute

    anim.ASCII = args.ascii
    S = compute(history.load_history(args.shell, args.file))

    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if interactive and not args.summary:
        try:
            slides.play(S, auto=args.auto)
        except KeyboardInterrupt:
            pass
    print(slides.summary(S, color=sys.stdout.isatty()))


if __name__ == "__main__":
    main()
