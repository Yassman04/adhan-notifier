"""Where prayer times come from. Each provider gives one city's times."""

import datetime
from abc import ABC, abstractmethod

import requests

from api import get_prayer_times

ALADHAN_URL = "https://api.aladhan.com/v1/timingsByCity/{date}"
PRAYER_NAMES = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]


class PrayerTimesProvider(ABC):
    """The shape every city's provider must follow."""

    name: str 
    timezone: str  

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


class AladhanProvider(PrayerTimesProvider):
    """Prayer times for any city from aladhan.com (no API key needed)."""

    def __init__(
        self,
        name: str,
        city: str,
        country: str,
        timezone: str,
        method: int = 3,  
        school: int = 0,  
    ) -> None:
        self.name = name
        self.city = city
        self.country = country
        self.timezone = timezone
        self.method = method
        self.school = school

    def get_times(self, day: datetime.date) -> dict[str, str]:
        url = ALADHAN_URL.format(date=day.strftime("%d-%m-%Y"))
        params = {
            "city": self.city,
            "country": self.country,
            "method": self.method,
            "school": self.school,
        }
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        timings = response.json()["data"]["timings"]
        return {name: timings[name][:5] for name in PRAYER_NAMES}


if __name__ == "__main__":
    beirut = AladhanProvider("Beirut", "Beirut", "Lebanon", "Asia/Beirut", method=5)
    print(beirut.get_times(datetime.date.today()))