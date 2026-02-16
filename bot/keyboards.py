"""Клавиатуры для бота"""

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton
)
from bot.config_simple import get_text


def get_main_menu(lang: str = "ru") -> InlineKeyboardMarkup:
    """Главное меню бота"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔮 Прогноз на сегодня",
                callback_data="action:predict"
            )
        ],
        [
            InlineKeyboardButton(
                text="📅 Матчи недели",
                callback_data="action:week_matches"
            )
        ],
        [
            InlineKeyboardButton(
                text="🏆 Топ лиги",
                callback_data="action:top_leagues"
            )
        ],
        [
            InlineKeyboardButton(
                text="📊 Таблица лидеров",
                callback_data="action:leaderboard"
            ),
            InlineKeyboardButton(
                text="⚙️ Настройки",
                callback_data="action:settings"
            )
        ],
        [
            InlineKeyboardButton(
                text=get_text("invite_friends", lang),
                callback_data="action:invite"
            )
        ]
    ])
    return keyboard


def get_settings_menu(lang: str = "ru") -> InlineKeyboardMarkup:
    """Меню настроек"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=f"🌍 {get_text('language', lang)}",
                callback_data="settings:language"
            )
        ],
        [
            InlineKeyboardButton(
                text=f"🎭 {get_text('humor_level', lang)}",
                callback_data="settings:humor"
            )
        ],
        [
            InlineKeyboardButton(
                text=get_text("back", lang),
                callback_data="action:back_to_main"
            )
        ]
    ])
    return keyboard


def get_language_menu() -> InlineKeyboardMarkup:
    """Выбор языка"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🇷🇺 Русский",
                callback_data="lang:ru"
            ),
            InlineKeyboardButton(
                text="🇬🇧 English",
                callback_data="lang:en"
            )
        ],
        [
            InlineKeyboardButton(
                text="◀️ Back",
                callback_data="action:settings"
            )
        ]
    ])
    return keyboard


def get_humor_menu(lang: str = "ru") -> InlineKeyboardMarkup:
    """Выбор уровня юмора"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="😐 Serious",
                callback_data="humor:serious"
            )
        ],
        [
            InlineKeyboardButton(
                text="😊 Light",
                callback_data="humor:light"
            )
        ],
        [
            InlineKeyboardButton(
                text="😈 Spicy",
                callback_data="humor:spicy"
            )
        ],
        [
            InlineKeyboardButton(
                text=get_text("back", lang),
                callback_data="action:settings"
            )
        ]
    ])
    return keyboard


def get_share_keyboard(prediction_id: int, lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура для шаринга прогноза"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📝 Сделать пост",
                callback_data=f"share:post:{prediction_id}"
            ),
            InlineKeyboardButton(
                text="📤 Поделиться",
                callback_data=f"share:telegram:{prediction_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data=f"predict:refresh:{prediction_id}"
            ),
            InlineKeyboardButton(
                text="📊 Подробнее",
                callback_data=f"predict:details:{prediction_id}"
            )
        ]
    ])
    return keyboard