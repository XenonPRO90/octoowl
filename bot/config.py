"""Конфигурация бота"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
import os
from dotenv import load_dotenv

# Загружаем .env файл
load_dotenv()


class Settings(BaseSettings):
    """Настройки приложения"""

    # Telegram
    telegram_bot_token: str = Field(..., env="TELEGRAM_BOT_TOKEN")
    admin_ids: List[int] = Field(default_factory=list, env="ADMIN_IDS")

    # Database
    database_url: str = Field(
        default="postgresql://octoowl:octoowl_password@localhost:5432/octoowl",
        env="DATABASE_URL"
    )
    redis_url: str = Field(
        default="redis://localhost:6379",
        env="REDIS_URL"
    )

    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=True, env="DEBUG")

    # Bot Settings
    default_language: str = Field(default="ru", env="DEFAULT_LANGUAGE")

    # API Keys (пока не используем)
    api_football_key: str = Field(default="", env="API_FOOTBALL_KEY")
    openai_api_key: str = Field(default="", env="OPENAI_API_KEY")

    class Config:
        env_file = ".env"
        case_sensitive = False


# Создаём экземпляр настроек
settings = Settings()


# Тексты бота на разных языках
TEXTS = {
    "ru": {
        "welcome": """
🦉🐙 Привет, {name}!

Я OctoOwl — самый харизматичный предсказатель футбола!

У меня 8 щупалец для анализа данных и мудрость совы для принятия решений.

🎯 Что я умею:
• Предсказывать результаты матчей ЧМ 2026
• Симулировать весь турнир
• Создавать мемные прогнозы для соцсетей
• Подстраивать юмор под твой вкус

Выбери, что тебя интересует:
        """,
        "help": """
📚 Доступные команды:

/start - Начать работу с ботом
/help - Показать эту справку
/predict - Получить прогноз на матч
/team - Информация о команде
/simulate - Симулировать турнир
/settings - Настройки (язык, юмор)

🎭 Уровни юмора:
• Serious (😐) - только факты
• Light (😊) - лёгкая ирония
• Spicy (😈) - дерзкий OctoOwl

Пригласи друзей командой /invite и получи статус Гуру!
        """,
        "no_matches": "🔮 Пока нет доступных матчей для прогноза",
        "choose_match": "⚽ Выбери матч для прогноза:",
        "loading": "🐙 Мои щупальца анализируют данные...",
        "error": "😵 Упс! Что-то пошло не так. Попробуй ещё раз!",
        "settings": "⚙️ Настройки",
        "language": "🌍 Язык",
        "humor_level": "🎭 Уровень юмора",
        "back": "◀️ Назад",
        "share": "📤 Поделиться",
        "invite_friends": "👥 Пригласить друзей",
    },
    "en": {
        "welcome": """
🦉🐙 Hello, {name}!

I'm OctoOwl — the most charismatic football predictor!

I have 8 tentacles for data analysis and owl's wisdom for decision making.

🎯 What I can do:
• Predict World Cup 2026 match results
• Simulate the entire tournament
• Create meme predictions for social media
• Adjust humor to your taste

Choose what interests you:
        """,
        "help": """
📚 Available commands:

/start - Start working with the bot
/help - Show this help
/predict - Get match prediction
/team - Team information
/simulate - Simulate tournament
/settings - Settings (language, humor)

🎭 Humor levels:
• Serious (😐) - facts only
• Light (😊) - light irony
• Spicy (😈) - cheeky OctoOwl

Invite friends with /invite and get Guru status!
        """,
        "no_matches": "🔮 No matches available for prediction yet",
        "choose_match": "⚽ Choose a match for prediction:",
        "loading": "🐙 My tentacles are analyzing data...",
        "error": "😵 Oops! Something went wrong. Try again!",
        "settings": "⚙️ Settings",
        "language": "🌍 Language",
        "humor_level": "🎭 Humor level",
        "back": "◀️ Back",
        "share": "📤 Share",
        "invite_friends": "👥 Invite friends",
    }
}


def get_text(key: str, lang: str = "ru", **kwargs) -> str:
    """Получить текст на нужном языке"""
    text = TEXTS.get(lang, TEXTS["ru"]).get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text