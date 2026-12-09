"""BrainBae's clock: Polish time (Europe/Warsaw), whatever the server's own time zone.

Render's servers run on UTC and ignore the TZ setting, so request timestamps and
the allowed session dates use this clock instead of the server's local time.
Another zone can be chosen with the BRAINBAE_TIMEZONE setting.
"""

import os
from datetime import datetime
from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo(os.environ.get("BRAINBAE_TIMEZONE", "Europe/Warsaw"))


def now():
    return datetime.now(TIMEZONE)


def today():
    return now().date()
