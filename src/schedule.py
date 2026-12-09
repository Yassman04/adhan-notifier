"""Decide which prayers are due and build the daily timetable message."""

import datetime


def prayers_due(
    times: dict[str, str], now_hhmm: str, already_sent: set[str]
) -> list[str]:
    """Return the names of prayers whose time is now and haven't been sent yet."""
    return [
        name for name, t in times.items() if t == now_hhmm and name not in already_sent
    ]


def format_timetable(city: str, day: datetime.date, times: dict[str, str]) -> str:
    """Build the morning message listing all of the day's prayer times."""
    lines = [f"**{city} prayer times for {day:%A %d %B}**"]
    lines += [f"{name}: {t}" for name, t in times.items()]
    return "\n".join(lines)
