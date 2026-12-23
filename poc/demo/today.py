from datetime import datetime
from zoneinfo import ZoneInfo


def today() -> str:
    return datetime.now(ZoneInfo("Asia/Riyadh")).date().isoformat()
