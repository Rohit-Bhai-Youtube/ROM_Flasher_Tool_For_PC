import os
import sys
import threading
import traceback
import datetime

_LOCK = threading.Lock()
_MAX_BYTES = 2 * 1024 * 1024


def _log_path():
    user_home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    folder = os.path.join(user_home, "Desktop", "ROM_Flasher_Storage", "logs")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "app.log")


def write_log(level, message):
    """Append one line to logs/app.log. Never raises, so logging can't break the app."""
    try:
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{stamp}] {level}: {message}\n"
        with _LOCK:
            path = _log_path()
            if os.path.exists(path) and os.path.getsize(path) > _MAX_BYTES:
                os.replace(path, path + ".old")
            with open(path, "a", encoding="utf-8", errors="replace") as fh:
                fh.write(line)
        if sys.stderr is not None:
            try:
                sys.stderr.write(line)
            except Exception:
                pass
    except Exception:
        pass


def log_ignored(context=""):
    """Record an exception that was intentionally handled (used inside `except` blocks)."""
    try:
        tb = traceback.format_exc().strip()
        prefix = f"{context}: " if context else ""
        write_log("WARN", f"{prefix}handled exception\n{tb}")
    except Exception:
        pass


def log_error(context, exc=None):
    """Record a real error that the user should be able to report."""
    detail = f"{type(exc).__name__}: {exc}" if exc is not None else ""
    write_log("ERROR", f"{context} {detail}".strip())
