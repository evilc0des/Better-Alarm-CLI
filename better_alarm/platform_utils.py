import os
import sys
from pathlib import Path


def get_data_dir() -> Path:
    env = os.environ.get("BETTER_ALARM_DATA_DIR")
    if env:
        return Path(env)
    if os.name == "nt":
        return Path(os.environ.get("APPDATA", Path.home())) / "better-alarm"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "better-alarm"
    return Path.home() / ".config" / "better-alarm"


def is_process_alive(pid: int) -> bool:
    if os.name == "nt":
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x0400, False, pid)
        if handle:
            kernel32.CloseHandle(handle)
            return True
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
