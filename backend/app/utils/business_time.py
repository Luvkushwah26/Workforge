from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.config import settings


def business_today(now=None):
    """Use the configured business day consistently, regardless of server locale."""
    return (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(settings.business_timezone)).date()
