import threading
from .model import Alarm, AlarmStatus, AlarmType
from .audio import NoOpAudio
from .notifications import NoOpNotifications

AUTO_DISMISS_SECONDS = 10 * 60

_DAY_ABBREVS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _current_day_matches(now, alarm):
    if alarm.alarm_type != AlarmType.RECURRING or alarm.days is None:
        return True
    day = now.strftime("%a").lower()[:3]
    return day in alarm.days


def _alarm_time_reached(now, alarm):
    if alarm.alarm_type == AlarmType.RECURRING:
        return now.time() >= alarm.time.time()
    return alarm.time <= now


def _time_diff_seconds(now, alarm):
    alarm_time_today = now.replace(hour=alarm.time.hour, minute=alarm.time.minute, second=alarm.time.second, microsecond=alarm.time.microsecond)
    diff = (alarm_time_today - now).total_seconds()
    return diff


class Scheduler:
    def __init__(self, clock):
        self.clock = clock
        self._running = False
        self._wake_event = threading.Event()
        self._audio_running = False
        self._notified_ids = set()

    def start(self, store, audio, notifications=None):
        self._running = True
        self._wake_event.clear()
        thread = threading.Thread(target=self._run, args=(store, audio, notifications), daemon=True)
        thread.start()
        return thread

    def stop(self):
        self._running = False
        self._wake_event.set()

    def wake(self):
        self._wake_event.set()

    def seconds_until_next_event(self, alarms):
        now = self.clock.now()
        candidates = []
        for alarm in alarms:
            if alarm.status == AlarmStatus.ACTIVE:
                if alarm.alarm_type == AlarmType.RECURRING:
                    if _current_day_matches(now, alarm):
                        diff = _time_diff_seconds(now, alarm)
                        candidates.append(diff)
                else:
                    diff = (alarm.time - now).total_seconds()
                    candidates.append(diff)
            elif alarm.status == AlarmStatus.TRIGGERING and alarm.triggered_at is not None:
                diff = AUTO_DISMISS_SECONDS - (now - alarm.triggered_at).total_seconds()
                candidates.append(diff)
            elif alarm.status == AlarmStatus.SNOOZED and alarm.snooze_until is not None:
                diff = (alarm.snooze_until - now).total_seconds()
                candidates.append(diff)
        if not candidates:
            return None
        return max(0, min(candidates))

    def _run(self, store, audio, notifications=None):
        while self._running:
            self._wake_event.clear()
            alarms = store.load_all()
            self.tick(alarms, audio=audio, notifications=notifications)
            store.update_all(alarms)
            seconds = self.seconds_until_next_event(alarms)
            if seconds is None:
                self._wake_event.wait()
                continue
            if seconds > 0:
                if self._wake_event.wait(timeout=seconds):
                    continue
            if not self._running:
                break

    def tick(self, alarms: list, audio=None, notifications=None):
        if audio is None:
            audio = NoOpAudio()
        if notifications is None:
            notifications = NoOpNotifications()
        now = self.clock.now()
        any_triggering = False
        for alarm in alarms:
            if alarm.status == AlarmStatus.ACTIVE and _alarm_time_reached(now, alarm) and _current_day_matches(now, alarm):
                alarm.status = AlarmStatus.TRIGGERING
                alarm.triggered_at = now
            elif alarm.status == AlarmStatus.SNOOZED and alarm.snooze_until is not None and alarm.snooze_until <= now:
                alarm.status = AlarmStatus.TRIGGERING
                alarm.triggered_at = now
            elif alarm.status == AlarmStatus.TRIGGERING and alarm.triggered_at is not None:
                if (now - alarm.triggered_at).total_seconds() >= AUTO_DISMISS_SECONDS:
                    if alarm.alarm_type == AlarmType.RECURRING:
                        alarm.status = AlarmStatus.ACTIVE
                        alarm.triggered_at = None
                    else:
                        alarm.status = AlarmStatus.DISMISSED
            if alarm.status == AlarmStatus.TRIGGERING:
                any_triggering = True
                if alarm.id not in self._notified_ids:
                    notifications.notify(alarm.label)
                    self._notified_ids.add(alarm.id)
        if any_triggering:
            if not self._audio_running:
                audio.start()
                self._audio_running = True
        else:
            if self._audio_running:
                audio.stop()
                self._audio_running = False
            self._notified_ids.clear()
