"""Fetch today's prayer times from the London Prayer Times API."""

import os

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("PRAYER_API_KEY")
URL = "https://www.londonprayertimes.com/api/times/"

PRAYERS = {
    "Fajr": "fajr",
    "Dhuhr": "dhuhr",
    "Asr": "asr",
    "Maghrib": "magrib",
    "Isha": "isha",
}


def get_prayer_times() -> dict[str, str]:
    """Return today's start times, e.g. {"Fajr": "06:02", "Dhuhr": "11:55", ...}."""
    if not API_KEY:
        raise SystemExit("PRAYER_API_KEY is missing - check your .env file")

    params = {"format": "json", "key": API_KEY, "24hours": "true"}
    response = requests.get(URL, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    return {name: data[key] for name, key in PRAYERS.items()}


if __name__ == "__main__":
    for name, time in get_prayer_times().items():
        print(f"{name:<8} {time}")
