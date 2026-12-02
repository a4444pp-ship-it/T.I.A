import logging
from telegram.ext import Application
from tia_bot.config import BOT_TOKEN, validate_config
from tia_bot.db import connect, close
from tia_bot.handlers import register_handlers

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

async def post_init(application: Application):
    await connect()
    logging.info("MongoDB connected; T.I.A bot is ready.")

async def post_shutdown(application: Application):
    await close()

def main():
    validate_config()
    app = (Application.builder()
           .token(BOT_TOKEN)
           .post_init(post_init)
           .post_shutdown(post_shutdown)
           .build())
    register_handlers(app)
    app.run_polling(allowed_updates=["message", "callback_query"])

if __name__ == "__main__":
    main()
