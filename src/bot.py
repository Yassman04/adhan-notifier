import datetime
import os
from zoneinfo import ZoneInfo

import discord
from discord.ext import tasks
from dotenv import load_dotenv

from fetch_times import get_prayer_times

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = int(os.getenv("DISCORD_CHANNEL_ID"))
LONDON = ZoneInfo("Europe/London")

intents = discord.Intents.default()
client = discord.Client(intents=intents)

prayer_times = {}      # today's times, e.g. {"Fajr": "06:12", ...}
sent_today = set()     # prayers already announced today
current_date = None    # which day prayer_times belongs to


@tasks.loop(seconds=30)
async def check_prayers():
    global prayer_times, current_date
    now = datetime.datetime.now(LONDON)

    # New day: fetch today's times and reset what's been sent
    if now.date() != current_date:
        prayer_times = get_prayer_times()
        sent_today.clear()
        current_date = now.date()

    now_hhmm = now.strftime("%H:%M")

    for name, time in prayer_times.items():
        if (time == now_hhmm) and (name not in sent_today):
            channel = await client.fetch_channel(CHANNEL_ID)
            await channel.send(f"It's time for {name} 🕌")
            sent_today.add(name)


@check_prayers.before_loop
async def wait_for_login():
    await client.wait_until_ready()


@client.event
async def on_ready():
    print(f"Logged in as {client.user}")
    if not check_prayers.is_running():
        check_prayers.start()


client.run(TOKEN)