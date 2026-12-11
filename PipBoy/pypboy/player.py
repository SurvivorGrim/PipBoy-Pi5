"""Live numbers for the STAT tab's footer (when settings.LIVE_STATUS is on):
- LEVEL: days since this Pip-Boy first ran, plus LEVEL_START
- XP bar: how much of today has gone by (it "levels up" at midnight)
- HP: the battery level, if the Pi has a battery (e.g. a UPS HAT)
"""
import datetime

import pypboy.sysinfo as sysinfo
import settings


def level():
    try:
        first = datetime.date.fromisoformat(settings.FIRST_RUN)
    except (TypeError, ValueError):
        first = datetime.date.today()
    return settings.LEVEL_START + max(0, (datetime.date.today() - first).days)


def xp():
    """Percent of today elapsed (0-100)."""
    now = datetime.datetime.now()
    return int((now.hour * 3600 + now.minute * 60 + now.second) / 864)


def status_footer():
    """STATUS_FOOTER with the live values filled in: [HP, LEVEL, AP, XP bar, bar centred]."""
    sections = list(settings.STATUS_FOOTER)
    if not settings.LIVE_STATUS:
        return sections
    battery = sysinfo.get().get("battery")
    if battery is not None:
        sections[0] = "HP %d/100" % battery
    sections[1] = "LEVEL %d" % level()
    sections[3] = xp()
    return sections
