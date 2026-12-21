
from datetime import datetime, timedelta, timezone


COOLDOWN_MINUTES = 180


def can_send_alert(last_alert_time, current_time):

    if last_alert_time is None:
        return True

    elapsed = current_time - last_alert_time

    return elapsed >= timedelta(
        minutes=COOLDOWN_MINUTES
    )


def test_first_alert():

    now = datetime.now(timezone.utc)

    assert can_send_alert(None, now)


def test_alert_blocked_during_cooldown():

    now = datetime.now(timezone.utc)

    last = now - timedelta(minutes=60)

    assert not can_send_alert(last, now)


def test_alert_allowed_after_cooldown():

    now = datetime.now(timezone.utc)

    last = now - timedelta(minutes=181)

    assert can_send_alert(last, now)
