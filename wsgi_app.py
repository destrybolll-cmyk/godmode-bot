import sys, os, asyncio, logging, threading, sqlite3
sys.path.insert(0, os.path.dirname(__file__))
os.chdir(os.path.dirname(__file__))

from flask import Flask, request, jsonify
from telegram import Update
import bot

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

db_path = os.path.join(os.path.dirname(__file__), "godmode.db")
conn = sqlite3.connect(db_path)
conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY, username TEXT, full_name TEXT, joined_at TEXT,
        training_day INTEGER DEFAULT 0, training_started_at TEXT,
        challenge_key TEXT, challenge_day INTEGER DEFAULT 0, challenge_started_at TEXT
    );
    CREATE TABLE IF NOT EXISTS training_completed (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, day INTEGER, completed_at TEXT
    );
    CREATE TABLE IF NOT EXISTS challenge_completed (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, challenge TEXT,
        day INTEGER, task_index INTEGER, completed_at TEXT
    );
    CREATE TABLE IF NOT EXISTS habit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, habit TEXT, date TEXT,
        UNIQUE(user_id, habit, date)
    );
    CREATE TABLE IF NOT EXISTS user_schedule (
        user_id INTEGER PRIMARY KEY,
        wake_up TEXT DEFAULT '06:00', sleep_time TEXT DEFAULT '23:00',
        deep_work1_start TEXT DEFAULT '07:00', deep_work1_end TEXT DEFAULT '11:00',
        deep_work2_start TEXT DEFAULT '13:00', deep_work2_end TEXT DEFAULT '16:30',
        meal_break TEXT DEFAULT '12:00', training_time TEXT DEFAULT '11:00',
        morning_routine_minutes INTEGER DEFAULT 30, has_schedule INTEGER DEFAULT 0
    );
""")
conn.close()
logger.info("DB sync init done")

_bot_app = None
_bot_lock = threading.Lock()

def _init_bot():
    global _bot_app
    if _bot_app is not None:
        return
    with _bot_lock:
        if _bot_app is not None:
            return
        try:
            logger.info("Starting bot polling...")
            app = bot.create_app()
            app.job_queue.run_repeating(
                bot.daily_job,
                interval=bot.timedelta(minutes=1),
                first=10.0,
                name="schedule_check",
            )

            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            async def _start():
                await app.initialize()
                await app.start()
                await app.updater.start_polling(drop_pending_updates=True)
                return app

            _bot_app = loop.run_until_complete(_start())
            threading.Thread(target=loop.run_forever, daemon=True).start()
            logger.info("Bot ready!")
        except Exception as e:
            logger.error(f"Bot init FAILED: {e}", exc_info=True)

_bot_init_thread = threading.Thread(target=_init_bot, daemon=True)
_bot_init_thread.start()

flask_app = Flask(__name__)

@flask_app.route("/")
def index():
    return jsonify({"status": "ok", "bot_ready": _bot_app is not None})

@flask_app.route("/health")
def health():
    return "ok", 200

application = flask_app

if __name__ == "__main__":
    flask_app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
