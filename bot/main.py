"""Главный файл бота OctoOwl"""

import asyncio
import logging
import sys
import os
import certifi

# Исправляем SSL для macOS
os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from bot.config_simple import settings
from bot.handlers import start_router, settings_router, predictions_router
try:
    from bot.handlers.predictions_live import live_router
    has_live = True
except ImportError:
    has_live = False
    live_router = None

# Настройка логирования
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        # logging.FileHandler('bot.log')  # Добавим позже
    ]
)

logger = logging.getLogger(__name__)


async def main():
    """Запуск бота"""
    logger.info("🦉🐙 Starting OctoOwl bot...")

    # Инициализация бота
    bot = Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    # Инициализация диспетчера
    dp = Dispatcher()

    # Подключаем роутеры
    dp.include_router(start_router)
    dp.include_router(settings_router)
    dp.include_router(predictions_router)
    if has_live and live_router:
        dp.include_router(live_router)
        logger.info("✅ Live predictions router loaded")

    # Запускаем бота
    logger.info("🚀 Bot is running!")
    try:
        await dp.start_polling(bot, drop_pending_updates=True)
    finally:
        await bot.session.close()
        logger.info("🛑 Bot stopped")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)