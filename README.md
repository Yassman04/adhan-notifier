# Adhan Notifier

A Python service that posts daily prayer times to Discord and sends an alert when each prayer is due. It's set up for London out of the box, and you can add any other city in the world in a few steps (see [Adding another city](#adding-another-city)). It runs 24/7 on a Raspberry Pi.

## Features

- **Daily timetable:** each morning, a message with all of the day's prayer times
- **Prayer alerts:** a message when each prayer time arrives (Fajr, Dhuhr, Asr, Maghrib, Isha)
- **No duplicate alerts:** tracks what has already been sent today and resets at local midnight
- **Any city:** add more locations, each with its own timezone, calculation method and Discord channel
- **Always on:** runs as a systemd service and restarts itself if it crashes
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
| `src/provider.py` | `PrayerTimesProvider` base class with two implementations: `LondonProvider` (londonprayertimes.com) and `AladhanProvider` (api.aladhan.com, works for any city) |
| `src/api.py` | Calls the London Prayer Times API |
| `src/schedule.py` | `prayers_due()` decides which prayers should be sent now; `format_timetable()` builds the daily message |
| `src/discord_webhook.py` | Sends a message to a Discord webhook (with a timeout and error checking) |
| `src/main.py` | Sets up each location and runs the main loop |

## Why a webhook instead of a bot

The app only needs to *send* messages, never read them or respond. A Discord webhook does exactly that:

- **Smaller security risk:** a webhook URL can only post to one channel. A bot token can access everything the bot has permission for.
- **Simpler:** no bot account, gateway connection or extra library; it's just an HTTP POST with `requests`.

---

## Getting started (London)

### 1. Get what you need

- Python 3.11+
- A free API key from [London Prayer Times](https://www.londonprayertimes.com/api/)
- A Discord webhook for the channel you want the messages in: **Channel settings → Integrations → Webhooks → New Webhook → Copy Webhook URL**

### 2. Install

```bash
git clone https://github.com/Yassman04/adhan-notifier.git
cd adhan-notifier
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Add your settings

```bash
cp .env.example .env             # Windows: copy .env.example .env
```

Open `.env` and fill in:

```
PRAYER_API_KEY=your-api-key
DISCORD_WEBHOOK_URL=your-london-webhook-url
```

`.env` is in `.gitignore`, so your keys never reach GitHub. Never commit it.

### 4. Run it

```bash
python src/main.py
```

The day's timetable is posted to your channel, followed by an alert at each prayer time. Any other city without a webhook in `.env` is skipped with a warning in the log, which is expected.

---

## Adding another city

London times come from londonprayertimes.com. Every other city uses the free [Aladhan API](https://aladhan.com/prayer-times-api), which needs no API key.

### Step 1: Create a Discord webhook for the new city

It's a good idea to use a separate channel for each city (for example `#insert-city-adhan`). Create a webhook there and copy its URL.

### Step 2: Add the webhook to `.env`

Give it a clear name:

```
DISCORD_WEBHOOK_URL_INSERT_CITY=your-webhook-url
```

Add the same name (with no value) to `.env.example`, so other people know it exists.

### Step 3: Find your city's settings

You need four things:

| Setting | Placeholder | How to find yours |
|---------|-------------|-------------------|
| City | `"Insert City"` | The city name in English, e.g. `"Dubai"` |
| Country | `"Insert Country"` | The country name in English, e.g. `"United Arab Emirates"` |
| Timezone | `"Insert/Timezone"` | Your [IANA timezone name](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones), e.g. `"Asia/Dubai"`, `"America/New_York"` |
| Calculation method | `INSERT_METHOD` | The method your local mosque or prayer app uses. The full list is on the [Aladhan methods page](https://aladhan.com/calculation-methods). Common ones: `2` ISNA (North America), `3` Muslim World League, `4` Umm al-Qura (Makkah), `5` Egyptian |

There's also an optional `school` setting for the Asr calculation: `0` = Shafi'i (default) and `1` = Hanafi.

**Tip:** compare the times with a prayer app or mosque timetable for your city. If they're off by more than a minute or two, try a different method.

### Step 4: Add the city in `main.py`

In `build_locations()`, before `return locations`, add a block like this and fill in your city's values:

```python
insert_city_url = os.getenv("DISCORD_WEBHOOK_URL_INSERT_CITY", "")
if insert_city_url:
    insert_city = AladhanProvider(
        "Insert City",       # display name used in messages
        "Insert City",       # city
        "Insert Country",    # country
        "Insert/Timezone",   # IANA timezone
        method=INSERT_METHOD,
    )
    locations.append(Location(insert_city, insert_city_url))
else:
    log.warning("DISCORD_WEBHOOK_URL_INSERT_CITY not set - skipping Insert City")
```

If the webhook isn't in `.env`, that city is skipped and everything else keeps running.

### Step 5: Restart and check

```bash
python src/main.py
```

The first log line lists every city that loaded, e.g. `Adhan notifier started for: London, Insert City`. Each city's timetable should appear in its own channel.

You can add as many cities as you like this way. Each one runs on its own timezone, so a new day starts at that city's midnight.

---

## Running 24/7 on a Raspberry Pi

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

On the Pi, run `chmod 600 .env` so only your user can read your keys.

**To update:**

```bash
git pull && sudo systemctl restart adhan-notifier
```

## Tech

Python 3.11 · requests · python-dotenv · tzdata · systemd · ruff