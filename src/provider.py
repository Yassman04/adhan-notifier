"""Where prayer times come from. Each provider gives one city's times."""

import datetime
from abc import ABC, abstractmethod

from api import get_prayer_times


class PrayerTimesProvider(ABC):
    """The shape every city's provider must follow."""

    name: str        # e.g. "London"
    timezone: str    # e.g. "Europe/London"

    @abstractmethod
    def get_times(self, day: datetime.date) -> dict[str, str]:
        """Return that day's start times in the city's local time, e.g. {"Fajr": "06:02", ...}."""


class LondonProvider(PrayerTimesProvider):
    """East London Mosque times from londonprayertimes.com."""

    name = "London"
    timezone = "Europe/London"

    def get_times(self, day: datetime.date) -> dict[str, str]:
        # The London API gives today's times; `day` will matter once we add the monthly cache.
        return get_prayer_times()