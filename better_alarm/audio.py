import os
import subprocess
import threading
import time


class AudioFeedback:
    """Cross-platform audio loop that runs in a background thread."""

    def __init__(self):
        self._running = False
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def start(self):
        with self._lock:
            if self._running:
                return
            self._running = True
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

    def stop(self):
        with self._lock:
            self._running = False
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None

    def _loop(self):
        while True:
            with self._lock:
                if not self._running:
                    break
            self._beep()
            time.sleep(1)

    def _beep(self):
        if os.name == "nt":
            try:
                import winsound
                winsound.Beep(1000, 500)
            except Exception:
                pass
        elif os.name == "posix":
            if subprocess.run(["which", "paplay"], capture_output=True).returncode == 0:
                subprocess.run(
                    ["paplay", "/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga"],
                    capture_output=True,
                )
            else:
                print("\a")


class NoOpAudio:
    def start(self):
        pass

    def stop(self):
        pass
