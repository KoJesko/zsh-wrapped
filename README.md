# Animated version, see an example at: https://youtu.be/1WRKmJyXHQo

# zsh-wrapped
### *spotify wrapped for nerds — now animated, in ASCII*

A fork of [tillay/zsh-wrapped](https://github.com/tillay/zsh-wrapped) that turns the stats into a terminal animation.
____
This is a program that gives various stats about your terminal history in a visually appealing manner. 

This should work with fish, zsh, bash. (other shells may work too - it will try!)

### installation and running
To install:
```
git clone https://github.com/KoJesko/zsh-wrapped
cd zsh-wrapped
```
To run:
```
python3 wrapped.py
```

### animated mode (this fork)
____
`wrapped.py` now plays your stats as an animated, story-style slideshow right in the terminal — matrix-rain intro, decoding block-letter headlines, count-up numbers, growing bar charts, a sun/moon that travels to your peak hour, a flipping personality card, and fireworks at the end. When it finishes, a summary card is printed to your scrollback.

Pure Python standard library, no dependencies. Needs a terminal of at least 44x18; truecolor is used when `$COLORTERM` says it's supported, otherwise 256 colors.

| key | action |
| --- | --- |
| `space` / `enter` / `→` | finish the current animation, then next slide |
| `←` / `backspace` | previous slide |
| `q` / `esc` / `ctrl-c` | quit (the summary card is still printed) |

| flag | what it does |
| --- | --- |
| `--auto` | advance slides on their own |
| `--ascii` | plain ASCII only — no block or box-drawing characters |
| `--summary` | skip the show, just print the summary card |
| `--classic` | the original static printout (configure it in `classic.py`) |
| `--shell zsh\|bash\|fish` | override shell detection |
| `--file PATH` | read a specific history file |

When stdout isn't a terminal (e.g. piped), only the summary card is printed.

Files: `slides.py` (the story + player loop), `anim.py` (canvas, easing, effects, terminal control), `font.py` (the block-letter font), `stats.py` (the numbers), `persona.py` (your terminal personality), `parser.py` (history loading for zsh / bash / fish).

### Notes
____
To have time-based statistics, it needs either the ZSH or FISH shell - other shells do not take timestamps :(

If you have a weird shell, try manually setting the shell variable to your shell if something goes wrong. 

You can also remove the experimental modules if they cause problems with your system (modify classic.py).

I've been working on an experimental feature to show packages that were installed through the command line. This feature only works on arch-based and debian-based distributions as of now. 

Modify `classic.py` to configure the classic (`--classic`) output. I made that file work like a config file so it shouldn't be too hard to those who don't know python. 

The default config file has all the features included, and you can make modifications from there to colors and arguments and such. 

### Images
____
![image](https://github.com/user-attachments/assets/bde42cb9-d345-4849-956c-79d224555e8c)

![image](https://github.com/user-attachments/assets/4bfdffa6-e6da-4241-968b-0b107ba243f0)
