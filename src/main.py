"""Adhan notifier: post prayer times for each city to its own Discord channel."""

import datetime
import logging
import os
import time
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

from discord_webhook import send_message
from provider import AladhanProvider, LondonProvider, PrayerTimesProvider
from schedule import format_timetable, prayers_due

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("bot.log", encoding="utf-8")],
)
log = logging.getLogger("adhan")

load_dotenv()
CHECK_EVERY = 30  # seconds between checks


@dataclass
class Location:
    """One city: where its times come from, where to post, and today's state."""

    provider: PrayerTimesProvider
    webhook_url: str
    prayer_times: dict[str, str] = field(default_factory=dict)
    sent_today: set[str] = field(default_factory=set)
    current_date: datetime.date | None = None

    @property
    def name(self) -> str:
        return self.provider.name

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.provider.timezone)


def build_locations() -> list[Location]:
    """Create a Location for every city that has a webhook URL in .env."""
    london_url = os.getenv("DISCORD_WEBHOOK_URL", "")
    if not london_url:
        raise SystemExit("DISCORD_WEBHOOK_URL is missing - check your .env file")
    locations = [Location(LondonProvider(), london_url)]

    beirut_url = os.getenv("DISCORD_WEBHOOK_URL_BEIRUT", "")
    if beirut_url:
        beirut = AladhanProvider("Beirut", "Beirut", "Lebanon", "Asia/Beirut", method=5)
        locations.append(Location(beirut, beirut_url))
    else:
        log.warning("DISCORD_WEBHOOK_URL_BEIRUT not set - running London only")

    return locations


def check_location(loc: Location) -> None:
    """Fetch the day's times if it's a new day, then send any prayer that has started."""
    now = datetime.datetime.now(loc.tz)

    # New day (in this city's time zone): fetch times, post the timetable, reset what's been sent
    if now.date() != loc.current_date:
        try:
            loc.prayer_times = loc.provider.get_times(now.date())
        except (requests.RequestException, KeyError, ValueError):
            log.exception(f"[{loc.name}] Couldn't fetch prayer times, will try again next check")
            return

        loc.current_date = now.date()
        loc.sent_today.clear()
        log.info(f"[{loc.name}] Fetched prayer times for {loc.current_date}: {loc.prayer_times}")

        try:
            send_message(loc.webhook_url, format_timetable(loc.name, loc.current_date, loc.prayer_times))
        except requests.RequestException:
            log.exception(f"[{loc.name}] Couldn't send today's timetable")

    # Send a message for any prayer that has just started
    for prayer in prayers_due(loc.prayer_times, now.strftime("%H:%M"), loc.sent_today):
        try:
            send_message(loc.webhook_url, f"It's time for {prayer} 🕌")
        except requests.RequestException:
            log.exception(f"[{loc.name}] Couldn't send {prayer}, will try again next check")
            continue
        loc.sent_today.add(prayer)
        log.info(f"[{loc.name}] Sent {prayer} notification")


def main() -> None:
    locations = build_locations()
    log.info(f"Adhan notifier started for: {', '.join(loc.name for loc in locations)}")

    while True:
        for loc in locations:
            check_location(loc)
        time.sleep(CHECK_EVERY)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Stopped")