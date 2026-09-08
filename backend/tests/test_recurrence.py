from datetime import datetime, timezone
from app.services.recurrence import next_occurrence


def test_monthly_recurrence_preserves_month_end_anchor():
    january = datetime(2026, 1, 31, 10, tzinfo=timezone.utc)
    february = next_occurrence(january, "monthly", 1, 31)
    march = next_occurrence(february, "monthly", 1, 31)
    assert february.day == 28
    assert march.day == 31


def test_custom_interval_uses_days():
    date = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert (next_occurrence(date, "custom", 3, 1) - date).days == 3
