import datetime
import logging
import os
import time
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

from fetch_times import get_prayer_times

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("bot.log", encoding="utf-8")],
)
log = logging.getLogger("adhan")

load_dotenv()
WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL")
if not WEBHOOK_URL:
    raise SystemExit("DISCORD_WEBHOOK_URL is missing - check your .env file")

LONDON = ZoneInfo("Europe/London")
CHECK_EVERY = 30  # seconds between checks


def send_message(text):
    """Post a message to the Discord channel through the webhook."""
    response = requests.post(WEBHOOK_URL, json={"content": text}, timeout=10)
    response.raise_for_status()


def prayers_due(times, now_hhmm, already_sent):
    """Return the names of prayers whose time is now and haven't been sent yet."""
    return [name for name, t in times.items() if t == now_hhmm and name not in already_sent]


def format_timetable(day, times):
    """Build the morning message listing all of today's prayer times."""
    lines = [f"**Prayer times for {day:%A %d %B}**"]
    lines += [f"{name}: {t}" for name, t in times.items()]
    return "\n".join(lines)


def main():
    prayer_times = {}      # today's times, e.g. {"Fajr": "06:02", ...}
    sent_today = set()     # prayers already announced today
    current_date = None    # which day prayer_times belongs to
    log.info("Adhan notifier started")

    while True:
        now = datetime.datetime.now(LONDON)

        # New day: fetch today's times, post the timetable, reset what's been sent
        if now.date() != current_date:
            try:
                prayer_times = get_prayer_times()
            except (requests.RequestException, KeyError, ValueError):
                log.exception(f"Couldn't fetch prayer times, trying again in {CHECK_EVERY}s")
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