from datetime import datetime


class FakeClock:
    def __init__(self, now_str: str):
        self._now = datetime.fromisoformat(now_str.replace("T", " ") if "T" in now_str else now_str)

    def now(self) -> datetime:
        return self._now

    def sleep(self, seconds: float) -> None:
        self._now = self._now + __import__("datetime").timedelta(seconds=seconds)

    def advance(self, seconds: float) -> None:
        self._now = self._now + __import__("datetime").timedelta(seconds=seconds)


class RealClock:
    def now(self) -> datetime:
        return datetime.now()

    def sleep(self, seconds: float) -> None:
        __import__("time").sleep(seconds)
