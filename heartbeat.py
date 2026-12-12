"""Daily "still running" message, so you notice if scheduled runs stop."""
from datetime import datetime
from zoneinfo import ZoneInfo

UK = ZoneInfo("Europe/London")
HEARTBEAT_HOUR = 9  # send with the first run at or after 9am UK time


def heartbeat_due(last_date, now=None):
    """True if we haven't sent today's heartbeat and it's past HEARTBEAT_HOUR."""
    now = now or datetime.now(UK)
    return now.hour >= HEARTBEAT_HOUR and last_date != now.date().isoformat()


def heartbeat_message(rows):
    events = {row["event_id"] for row in rows}
    available = sum(1 for row in rows if row["status"] == "available")
    return (f"💓 Daily check-in: monitor is running. Tracking {len(events)} events, "
            f"{len(rows)} ticket tiers ({available} on sale).")
