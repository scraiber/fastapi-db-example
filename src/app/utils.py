from datetime import UTC, datetime


def generate_utc_time() -> datetime:
    return datetime.now(tz=UTC).replace(tzinfo=None)
