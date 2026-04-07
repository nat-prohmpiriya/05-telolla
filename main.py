import logging

from telegram.ext import ApplicationBuilder

from config import TELEGRAM_BOT_TOKEN
from database import init_db
from handlers.command_handler import register_command_handlers
from handlers.message_handler import register_message_handlers

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(application):
    await init_db()
    logger.info("Database initialized")


def main():
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN is not set!")
        return

    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).post_init(post_init).build()

    register_command_handlers(app)
    register_message_handlers(app)

    logger.info("TelOlla bot starting...")
    app.run_polling()


if __name__ == "__main__":
    main()
