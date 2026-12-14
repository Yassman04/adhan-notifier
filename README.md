# Adhan Notifier

A Python service that posts daily prayer times to Discord and sends an alert when each prayer is due. It currently runs for two cities, London and Beirut, each in its own Discord channel, and runs 24/7 on a Raspberry Pi.

## Features

- **Daily timetable:** each morning, a message with all of the day's prayer times
- **Prayer alerts:** a message when each prayer time arrives (Fajr, Dhuhr, Asr, Maghrib, Isha)
- **Multiple cities:** each location has its own prayer-time source, timezone and Discord channel
- **No duplicate alerts:** tracks what has already been sent today and resets at midnight (local time for each city)
- **Always on:** runs as a systemd service on a Raspberry Pi and restarts itself if it crashes
- **Logging:** to the console and to `bot.log`

## How it works

```
Prayer time provider  →  Scheduler  →  Discord webhook
(London API / Aladhan)   (what's due?)   (send message)
```

The main loop checks every 30 seconds. For each location it:

1. Fetches the day's prayer times (once per day, in that city's timezone)
2. Posts the morning timetable
3. Works out which prayers are due and haven't been sent yet
4. Sends an alert for each one through that location's webhook

### Project structure

| File | What it does |
|------|--------------|
| `src/provider.py` | `PrayerTimesProvider` base class with two implementations: `LondonProvider` (londonprayertimes.com) and `AladhanProvider` (api.aladhan.com, works for any city). Adding a new source means writing one new class without touching the rest. |
| `src/api.py` | Calls the London Prayer Times API |
| `src/schedule.py` | `prayers_due()` decides which prayers should be sent now; `format_timetable()` builds the daily message |
| `src/discord_webhook.py` | Sends a message to a Discord webhook (with a timeout and error checking) |
| `src/main.py` | Sets up each location and runs the main loop |

## Why a webhook instead of a bot

The app only needs to *send* messages, never read them or respond. A Discord webhook does exactly that:

- **Smaller security risk:** a webhook URL can only post to one channel. A bot token can access everything the bot has permission for.
- **Simpler:** no bot account, gateway connection or extra library; it's just an HTTP POST with `requests`.
- **One channel per city:** each location has its own webhook.

## Setup

**Requirements:** Python 3.11+, a [London Prayer Times](https://www.londonprayertimes.com/api/) API key, and a Discord webhook for each channel.

```bash
git clone https://github.com/Yassman04/adhan-notifier.git
cd adhan-notifier
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your own values
python src/main.py
```

### Environment variables

| Variable | Purpose |
|----------|---------|
| `PRAYER_API_KEY` | London Prayer Times API key |
| `DISCORD_WEBHOOK_URL` | Webhook for the London channel |
| `DISCORD_WEBHOOK_URL_BEIRUT` | Webhook for the Beirut channel |

`.env` is in `.gitignore`, so secrets never reach GitHub.

## Running on a Raspberry Pi

The app runs as a systemd service, so it starts on boot and restarts automatically if it crashes:

```ini
# /etc/systemd/system/adhan-notifier.service
[Unit]
Description=Adhan Notifier
After=network-online.target

[Service]
User=<your-user>
WorkingDirectory=/home/<your-user>/adhan-notifier
ExecStart=/home/<your-user>/adhan-notifier/.venv/bin/python src/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable --now adhan-notifier   # start now and on boot
sudo systemctl status adhan-notifier         # check it's running
journalctl -u adhan-notifier -f              # follow the logs
```

**To update:**

```bash
git pull && sudo systemctl restart adhan-notifier
```

On the Pi, run `chmod 600 .env` so only your user can read the secrets.

## Adding a new city

1. Create a Discord webhook for the new channel and add it to `.env`.
2. In `build_locations()` in `main.py`, add a location using `AladhanProvider` with the city, country, timezone and calculation method. For example, Beirut uses `method=5` (Egyptian General Authority of Survey).

## Tech

Python 3.11 · requests · python-dotenv · tzdata · systemd · ruff