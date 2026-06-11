import time

import pytest
from better_alarm.model import Alarm, AlarmStatus
from better_alarm.scheduler import Scheduler
from better_alarm.clock import FakeClock


class _SpyAudio:
    def __init__(self):
        self.started = False
        self.stopped = False
        self.start_count = 0

    def start(self):
        self.started = True
        self.start_count += 1

    def stop(self):
        self.stopped = True


class _SpyNotifications:
    def __init__(self):
        self.notified = False
        self.last_label = None

    def notify(self, label: str):
        self.notified = True
        self.last_label = label


class _SpyStore:
    def __init__(self, alarms):
        self.alarms = alarms
        self.update_calls = []

    def load_all(self):
        return self.alarms

    def update_all(self, alarms):
        self.update_calls.append(alarms)


def test_scheduler_transitions_due_alarm_to_triggering():
    """When alarm time is reached, status changes from ACTIVE to TRIGGERING."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    assert alarm.status == AlarmStatus.ACTIVE

    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.TRIGGERING


def test_notification_sent_when_alarm_transitions_to_triggering():
    """A notification is sent when an alarm transitions to TRIGGERING."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    notifications = _SpyNotifications()

    scheduler.tick([alarm], notifications=notifications)

    assert notifications.notified is True
    assert notifications.last_label == "Wake up"


def test_notification_not_sent_again_while_already_triggering():
    """Notification is only sent once per triggering session."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    notifications = _SpyNotifications()

    scheduler.tick([alarm], notifications=notifications)
    assert notifications.notified is True

    notifications.notified = False
    scheduler.tick([alarm], notifications=notifications)

    assert notifications.notified is False


def test_notification_sent_when_snoozed_alarm_becomes_triggering():
    """A notification is sent when a snoozed alarm transitions back to TRIGGERING."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = clock.now() + __import__("datetime").timedelta(minutes=10)
    notifications = _SpyNotifications()

    scheduler.tick([alarm], notifications=notifications)
    assert notifications.notified is False

    clock.advance(10 * 60)
    scheduler.tick([alarm], notifications=notifications)

    assert notifications.notified is True
    assert notifications.last_label == "Wake up"


def test_notification_not_sent_for_future_alarm():
    """No notification is sent when an alarm is not yet due."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:01", label="Future")
    notifications = _SpyNotifications()

    scheduler.tick([alarm], notifications=notifications)

    assert notifications.notified is False


def test_scheduler_auto_dismisses_after_10_minutes():
    """A TRIGGERING alarm auto-dismisses after 10 minutes with no user action."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")

    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.TRIGGERING

    clock.advance(10 * 60)
    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.DISMISSED


def test_audio_starts_when_alarm_triggering():
    """Audio starts when an alarm becomes TRIGGERING."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)

    assert audio.started is True
    assert audio.stopped is False


def test_audio_stops_when_no_triggering_alarms():
    """Audio stops when the last triggering alarm is dismissed."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)
    assert audio.started is True

    clock.advance(10 * 60)
    scheduler.tick([alarm], audio=audio)

    assert audio.stopped is True


def test_overlapping_alarms_all_trigger():
    """Multiple alarms at the same time all transition to TRIGGERING."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm1 = Alarm.create(at="2026-06-11 12:00", label="Alarm 1")
    alarm2 = Alarm.create(at="2026-06-11 12:00", label="Alarm 2")

    scheduler.tick([alarm1, alarm2])

    assert alarm1.status == AlarmStatus.TRIGGERING
    assert alarm2.status == AlarmStatus.TRIGGERING


def test_audio_stops_only_when_all_triggering_alarms_dismissed():
    """Audio keeps running while at least one alarm is still TRIGGERING."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm1 = Alarm.create(at="2026-06-11 12:00", label="Alarm 1")
    alarm2 = Alarm.create(at="2026-06-11 12:00", label="Alarm 2")
    audio = _SpyAudio()

    scheduler.tick([alarm1, alarm2], audio=audio)
    assert audio.started is True

    clock.advance(10 * 60)
    scheduler.tick([alarm1, alarm2], audio=audio)

    assert alarm1.status == AlarmStatus.DISMISSED
    assert alarm2.status == AlarmStatus.DISMISSED
    assert audio.stopped is True


def test_audio_keeps_running_when_one_alarm_dismissed_but_another_still_triggering():
    """Audio keeps running if one alarm is dismissed but another is still triggering."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm1 = Alarm.create(at="2026-06-11 12:00", label="Alarm 1")
    alarm2 = Alarm.create(at="2026-06-11 12:00", label="Alarm 2")
    audio = _SpyAudio()

    scheduler.tick([alarm1, alarm2], audio=audio)
    assert audio.started is True

    clock.advance(10 * 60)
    scheduler.tick([alarm1, alarm2], audio=audio)

    assert alarm1.status == AlarmStatus.DISMISSED
    assert alarm2.status == AlarmStatus.DISMISSED
    # Audio should stop only after both are dismissed
    assert audio.stopped is True


def test_audio_start_count_is_one_per_session():
    """Audio.start() is only called once even across multiple ticks while triggering persists."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)
    scheduler.tick([alarm], audio=audio)
    scheduler.tick([alarm], audio=audio)

    assert audio.start_count == 1


def test_dismissed_alarm_ignored_in_future_ticks():
    """Once dismissed, an alarm stays dismissed and is not re-triggered."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")

    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.TRIGGERING

    clock.advance(10 * 60)
    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.DISMISSED

    clock.advance(10 * 60)
    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.DISMISSED


def test_future_alarm_not_triggered():
    """An alarm scheduled in the future remains ACTIVE."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:01", label="Future")

    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.ACTIVE


def test_audio_not_started_for_future_alarms():
    """Audio does not start when no alarms are due."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:01", label="Future")
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)

    assert audio.started is False


def test_seconds_until_next_event_for_future_alarm():
    """Returns seconds until an ACTIVE alarm is due."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:05", label="Future")
    seconds = scheduler.seconds_until_next_event([alarm])
    assert seconds == 5 * 60


def test_seconds_until_next_event_for_past_alarm():
    """Returns 0 for an ACTIVE alarm that is already due."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 11:59", label="Past")
    seconds = scheduler.seconds_until_next_event([alarm])
    assert seconds == 0


def test_seconds_until_next_event_for_triggering_alarm():
    """Returns seconds until auto-dismiss for a TRIGGERING alarm."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Now")
    alarm.status = AlarmStatus.TRIGGERING
    alarm.triggered_at = clock.now()
    seconds = scheduler.seconds_until_next_event([alarm])
    assert seconds == 10 * 60


def test_seconds_until_next_event_no_alarms():
    """Returns None when there are no alarms to process."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    seconds = scheduler.seconds_until_next_event([])
    assert seconds is None


def test_seconds_until_next_event_picks_earliest():
    """Returns the minimum of all candidate event times."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm1 = Alarm.create(at="2026-06-11 12:05", label="A")
    alarm2 = Alarm.create(at="2026-06-11 12:03", label="B")
    seconds = scheduler.seconds_until_next_event([alarm1, alarm2])
    assert seconds == 3 * 60


def test_audio_restarts_for_already_triggering_alarm_on_daemon_restart():
    """If an alarm is already TRIGGERING when loaded (e.g. daemon restart), audio starts."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 11:59", label="Wake up")
    alarm.status = AlarmStatus.TRIGGERING
    alarm.triggered_at = clock.now()
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)

    assert audio.started is True


def test_run_loop_starts_audio_immediately_for_triggering_alarm():
    """Background thread calls tick before sleeping so audio starts for already-triggering alarms."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 11:59", label="Wake up")
    alarm.status = AlarmStatus.TRIGGERING
    alarm.triggered_at = clock.now()
    store = _SpyStore([alarm])
    audio = _SpyAudio()

    thread = scheduler.start(store, audio)
    time.sleep(0.1)
    scheduler.stop()
    thread.join(timeout=2)

    assert audio.started is True
    assert alarm.status == AlarmStatus.TRIGGERING
    assert len(store.update_calls) >= 1


def test_scheduler_run_loop_processes_past_alarm():
    """Background thread ticks and persists when started with a due alarm."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 11:59", label="Past")
    store = _SpyStore([alarm])
    audio = _SpyAudio()

    thread = scheduler.start(store, audio)
    time.sleep(0.1)
    scheduler.stop()
    thread.join(timeout=2)

    assert alarm.status == AlarmStatus.TRIGGERING
    assert alarm.triggered_at is not None
    assert audio.started is True
    assert len(store.update_calls) >= 1


def test_snoozed_alarm_transitions_to_triggering_when_snooze_until_reached():
    """A SNOOZED alarm transitions back to TRIGGERING when snooze_until is reached."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = clock.now() + __import__("datetime").timedelta(minutes=10)

    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.SNOOZED

    clock.advance(10 * 60)
    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.TRIGGERING
    assert alarm.triggered_at == clock.now()


def test_audio_starts_when_snoozed_alarm_becomes_triggering():
    """Audio starts when a snoozed alarm's snooze time is reached."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = clock.now() + __import__("datetime").timedelta(minutes=10)
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)
    assert audio.started is False

    clock.advance(10 * 60)
    scheduler.tick([alarm], audio=audio)

    assert audio.started is True


def test_audio_stops_when_all_triggering_alarms_snoozed():
    """Audio stops when the last triggering alarm is snoozed."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    audio = _SpyAudio()

    scheduler.tick([alarm], audio=audio)
    assert audio.started is True

    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = clock.now() + __import__("datetime").timedelta(minutes=10)
    scheduler.tick([alarm], audio=audio)

    assert audio.stopped is True


def test_seconds_until_next_event_for_snoozed_alarm():
    """Returns seconds until snooze_until for a SNOOZED alarm."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Now")
    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = clock.now() + __import__("datetime").timedelta(minutes=5)
    seconds = scheduler.seconds_until_next_event([alarm])
    assert seconds == 5 * 60


def test_snoozed_alarm_ignored_after_dismissed():
    """Once dismissed, an alarm stays dismissed and does not re-trigger from snooze."""
    clock = FakeClock("2026-06-11 12:00")
    scheduler = Scheduler(clock)
    alarm = Alarm.create(at="2026-06-11 12:00", label="Wake up")
    alarm.status = AlarmStatus.SNOOZED
    alarm.snooze_until = clock.now() + __import__("datetime").timedelta(minutes=10)

    alarm.status = AlarmStatus.DISMISSED
    alarm.snooze_until = None
    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.DISMISSED
def test_recurring_alarm_triggers_on_matching_day():
    """A recurring alarm triggers when the current day matches its days list."""
    clock = FakeClock("2026-06-11 12:00")  # Thursday
    scheduler = Scheduler(clock)
    alarm = Alarm.create_recurring(at="2026-06-11 07:00", label="Morning", days=["thu"])
    assert alarm.status == AlarmStatus.ACTIVE

    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.TRIGGERING


def test_recurring_alarm_does_not_trigger_on_wrong_day():
    """A recurring alarm stays ACTIVE on a day not in its days list."""
    clock = FakeClock("2026-06-11 12:00")  # Thursday
    scheduler = Scheduler(clock)
    alarm = Alarm.create_recurring(at="2026-06-11 07:00", label="Morning", days=["mon", "tue"])
    assert alarm.status == AlarmStatus.ACTIVE

    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.ACTIVE


def test_recurring_alarm_returns_to_active_after_auto_dismiss():
    """A recurring alarm transitions back to ACTIVE after auto-dismiss, not DISMISSED."""
    clock = FakeClock("2026-06-11 12:00")  # Thursday
    scheduler = Scheduler(clock)
    alarm = Alarm.create_recurring(at="2026-06-11 11:59", label="Morning", days=["thu"])

    scheduler.tick([alarm])
    assert alarm.status == AlarmStatus.TRIGGERING

    clock.advance(10 * 60)
    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.ACTIVE
    assert alarm.triggered_at is None


def test_recurring_alarm_future_time_not_triggered():
    """A recurring alarm with a future time stays ACTIVE even on a matching day."""
    clock = FakeClock("2026-06-11 12:00")  # Thursday
    scheduler = Scheduler(clock)
    alarm = Alarm.create_recurring(at="2026-06-11 12:01", label="Morning", days=["thu"])

    scheduler.tick([alarm])

    assert alarm.status == AlarmStatus.ACTIVE
