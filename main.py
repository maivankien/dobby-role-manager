import os
import discord
import schedule
import asyncio
from dotenv import load_dotenv
from discord.ext import commands
from src.topic import handle_topic
from src.role import sync_roles_from_json
from src.weekly_stats import format_weekly_stats
from src.database import init_database, upsert_user, get_weekly_summary


load_dotenv()
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
MOD_USER_ID = int(os.getenv('MOD_USER_ID'))

if not DISCORD_TOKEN:
    raise ValueError("DISCORD_TOKEN is not set")

if not MOD_USER_ID:
    raise ValueError("MOD_USER_ID is not set")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True


bot = commands.Bot(command_prefix='!', intents=intents)


async def handle_message(message: discord.Message):
    await upsert_user(message)
    await handle_topic(message)


@bot.event
async def on_ready():
    await init_database()
    await sync_roles_from_json(bot)
    schedule_weekly_stats()
    _ = asyncio.create_task(run_scheduler())
    print(f'{bot.user} is ready!')


async def handle_sendstats_command():
    try:
        stats = await get_weekly_summary(1)
        embed = format_weekly_stats(stats)

        target_user = bot.get_user(MOD_USER_ID)
        if target_user:
            await target_user.send(embed=embed)

    except Exception as e:
        print(f"Error sending statistics: {str(e)}")


def schedule_weekly_stats():
    print("Scheduled weekly stats to be sent at 8:00 AM every Monday")
    schedule.every().monday.at("08:00").do(
        lambda: asyncio.create_task(handle_sendstats_command()))


async def run_scheduler():
    while True:
        schedule.run_pending()
        await asyncio.sleep(60)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    await handle_message(message)


bot.run(DISCORD_TOKEN)
