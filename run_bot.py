import asyncio
import logging
from pathlib import Path
import sys, os

sys.path.insert(0, os.path.dirname(__file__))
os.chdir(os.path.dirname(__file__))

import bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

PORT = int(os.environ.get("PORT", 8000))

async def run():
    from telegram.request import HTTPXRequest
    logger.info("Starting bot in polling mode...")
    app = bot.create_app()
    bot.job_queue = app.job_queue
    app.job_queue.run_repeating(
        bot.daily_job,
        interval=bot.timedelta(minutes=1),
        first=10.0,
        name="schedule_check",
    )
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    logger.info("Bot is running!")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(run())
