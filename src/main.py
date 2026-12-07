"""Adhan notifier: post London prayer times to Discord."""

import datetime
import logging
import time
from zoneinfo import ZoneInfo

import requests

from discord_webhook import WEBHOOK_URL, send_message
from provider import LondonProvider
from schedule import format_timetable, prayers_due

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("adhan")

PROVIDER = LondonProvider()
TZ = ZoneInfo(PROVIDER.timezone)
CHECK_EVERY = 30  # seconds between checks


def main() -> None:
    if not WEBHOOK_URL:
        raise SystemExit("DISCORD_WEBHOOK_URL is missing - check your .env file")

    prayer_times: dict[str, str] = {}
    sent_today: set[str] = set()
    current_date: datetime.date | None = None
    log.info("Adhan notifier started")

    while True:
        now = datetime.datetime.now(TZ)

        # New day: fetch today's times, post the timetable, reset what's been sent
        if now.date() != current_date:
            try:
                prayer_times = PROVIDER.get_times(now.date())
            except (requests.RequestException, KeyError, ValueError):
                log.exception(
                    f"Couldn't fetch prayer times, trying again in {CHECK_EVERY}s"
                )
                time.sleep(CHECK_EVERY)
                continue

            current_date = now.date()
            sent_today.clear()
            log.info(f"Fetched prayer times for {current_date}: {prayer_times}")

            try:
                send_message(format_timetable(current_date, prayer_times))
            except requests.RequestException:
                log.exception("Couldn't send today's timetable")

        # Send a message for any prayer that has just started
        for name in prayers_due(prayer_times, now.strftime("%H:%M"), sent_today):
            try:
                send_message(f"It's time for {name} 🕌")
            except requests.RequestException:
                log.exception(f"Couldn't send {name}, will try again on the next check")
                continue
            sent_today.add(name)
            log.info(f"Sent {name} notification")

        time.sleep(CHECK_EVERY)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log.info("Stopped")
