import os

import requests
from dotenv import load_dotenv


load_dotenv()
api_key = os.getenv("PRAYER_API_KEY")
url = "https://www.londonprayertimes.com/api/times/"
if not api_key:
    raise SystemExit("PRAYER_API_KEY is missing - check your .env file")


PRAYERS = {
    "Fajr": "fajr",
    "Dhuhr": "dhuhr",
    "Asr": "asr",
    "Maghrib": "magrib",
    "Isha": "isha",
}


def get_prayer_times():
    """return today's prayer times"""

    params = {
        "format": "json",
        "key": api_key,
        "24hours": "true",
    }

    
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()

    times = response.json()

    prayer_dict = {name: times[key] for name, key in PRAYERS.items()}

    return prayer_dict


if __name__ == "__main__":
    for name, time in get_prayer_times().items():
        print(f"{name:<8} {time}")
