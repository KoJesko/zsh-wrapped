"""Shell history loading.

load_history() is the real API. The module-level names the original project
exposed (commands, binaries, timestamps, args_by_cmd, ...) are still available
for modules.py / experiments.py through a lazy PEP 562 __getattr__, so the
classic printer keeps working unchanged.
"""
import sys, os, datetime
from pathlib import Path
from collections import Counter

KNOWN_SHELLS = ("zsh", "bash", "fish", "sh", "ksh", "mksh", "dash", "ash")


def detect_shell() -> str:
    """Guess the user's shell: the parent process if it's a shell, else $SHELL."""
    parent = os.popen(f"ps -p {os.getppid()} -o comm= 2>/dev/null").read().strip()
    # strip the leading '-' of login shells ("-zsh" -> "zsh") and any path
    parent = os.path.basename(parent.lstrip("-"))
    if parent in KNOWN_SHELLS:
        return parent
    return os.path.basename(os.environ.get("SHELL", "")) or parent or "bash"


def history_path(shell: str) -> Path:
    histfile = os.environ.get("HISTFILE")
    if histfile and Path(histfile).expanduser().exists():
        return Path(histfile).expanduser()
    home = Path.home()
    if shell == "zsh":
        return Path(os.environ.get("ZDOTDIR", home)) / ".zsh_history"
    if shell == "fish":
        data = Path(os.environ.get("XDG_DATA_HOME", home / ".local/share"))
        return data / "fish" / "fish_history"
    return home / f".{shell}_history"


def _unmetafy(raw: bytes) -> bytes:
    """zsh stores bytes >= 0x83 as 0x83 followed by (byte ^ 32)."""
    if b"\x83" not in raw:
        return raw
    out, it = bytearray(), iter(raw)
    for b in it:
        out.append((next(it, 0x20) ^ 32) if b == 0x83 else b)
    return bytes(out)


def _parse_zsh(text):
    entries = []
    continuing = False
    for line in text.split("\n"):
        if continuing and entries:
            # multi-line command: zsh writes a trailing backslash before each newline
            cmd, ts = entries[-1]
            entries[-1] = (cmd[:-1] + "\n" + line, ts)
        elif line.startswith(": ") and ";" in line:
            meta, cmd = line.split(";", 1)
            try:
                ts = int(meta.split(":")[1].strip())
            except (ValueError, IndexError):
                ts = None
            entries.append((cmd, ts))
        elif line.strip():
            entries.append((line, None))  # plain (non-extended) history
        continuing = line.endswith("\\") and bool(entries)
    return entries


def _parse_fish(text):
    entries = []
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("- cmd:"):
            entries.append((s.split("cmd:", 1)[1].strip(), None))
        elif s.startswith("when:") and entries and entries[-1][1] is None:
            try:
                entries[-1] = (entries[-1][0], int(s.split("when:", 1)[1]))
            except ValueError:
                pass
    return entries


def _parse_plain(text):
    """bash & friends. With HISTTIMEFORMAT set, bash writes '#<epoch>' lines."""
    entries, ts = [], None
    for line in text.split("\n"):
        if line.startswith("#") and line[1:].strip().isdigit():
            ts = int(line[1:])
        elif line.strip():
            entries.append((line, ts))
            ts = None
    return entries


class History:
    """Parsed history plus the derived arrays the stats code wants."""

    def __init__(self, shell, path, entries):
        self.shell = shell
        self.HIST_FILE = self.path = path
        entries = [(c.strip(), ts) for c, ts in entries if c and c.strip()]
        self.history_entries = [{"cmd": c, "timestamp": ts} for c, ts in entries]
        self.entries = entries
        self.commands = [c for c, _ in entries]
        self.binaries = [c.split()[0] for c in self.commands]
        self.timestamps = [ts for _, ts in entries if ts]
        dts = [datetime.datetime.fromtimestamp(ts) for ts in self.timestamps]
        self.datetimes = dts
        self.hours = [d.hour for d in dts]
        self.days_of_week = Counter(d.strftime("%A") for d in dts)
        self.args_by_cmd = {}
        for cmd in self.commands:
            parts = cmd.split()
            lst = self.args_by_cmd.setdefault(parts[0], [])
            if len(parts) > 1:
                lst.append(" ".join(parts[1:]))


def load_history(shell=None, path=None) -> History:
    shell = shell or detect_shell()
    path = Path(path).expanduser() if path else history_path(shell)
    if not path.exists():
        sys.exit(f"Error: history file not found at '{path}' (detected shell: '{shell}').\n"
                 f"Try --shell zsh|bash|fish or --file PATH.")
    raw = path.read_bytes()
    if shell == "zsh":
        raw = _unmetafy(raw)
    text = raw.decode("utf-8", errors="replace")
    if shell == "zsh":
        entries = _parse_zsh(text)
    elif shell == "fish":
        entries = _parse_fish(text)
    else:
        entries = _parse_plain(text)
    if not entries:
        sys.exit(f"Error: no commands found in '{path}'.")
    return History(shell, path, entries)


# --- legacy module-level API (used by modules.py / experiments.py) ----------

_config = {"shell": None, "path": None}
_loaded = None
_LEGACY = ("shell", "HIST_FILE", "history_entries", "commands", "binaries",
           "timestamps", "hours", "days_of_week", "args_by_cmd")


def configure(shell=None, path=None):
    _config.update(shell=shell, path=path)


def __getattr__(name):
    global _loaded
    if name in _LEGACY:
        if _loaded is None:
            _loaded = load_history(**_config)
        return getattr(_loaded, name)
    raise AttributeError(name)


__all__ = ["sys", "os", "datetime", "Path", "Counter", *_LEGACY]
