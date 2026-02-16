"""Обработчики настроек"""

from aiogram import Router, F
from aiogram.types import CallbackQuery
from bot.config_simple import get_text
from bot.keyboards import (
    get_settings_menu,
    get_language_menu,
    get_humor_menu,
    get_main_menu
)
from bot.utils.user_manager import get_or_create_user, update_user_settings

router = Router()


@router.callback_query(F.data == "action:settings")
async def show_settings(callback: CallbackQuery):
    """Показать меню настроек"""
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    await callback.message.edit_text(
        get_text("settings", lang),
        reply_markup=get_settings_menu(lang)
    )
    await callback.answer()


@router.callback_query(F.data == "settings:language")
async def show_language_menu(callback: CallbackQuery):
    """Показать выбор языка"""
    await callback.message.edit_text(
        "Choose language / Выберите язык:",
        reply_markup=get_language_menu()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def change_language(callback: CallbackQuery):
    """Изменить язык"""
    new_lang = callback.data.split(":")[1]

    # Обновляем язык пользователя
    await update_user_settings(
        telegram_id=callback.from_user.id,
        language=new_lang
    )

    # Возвращаемся в главное меню
    await callback.message.edit_text(
        get_text("welcome", new_lang, name=callback.from_user.first_name or "friend"),
        reply_markup=get_main_menu(new_lang)
    )
    await callback.answer(f"✅ Language changed!")


@router.callback_query(F.data == "settings:humor")
async def show_humor_menu(callback: CallbackQuery):
    """Показать выбор уровня юмора"""
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    await callback.message.edit_text(
        get_text("humor_level", lang) + ":",
        reply_markup=get_humor_menu(lang)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("humor:"))
async def change_humor(callback: CallbackQuery):
    """Изменить уровень юмора"""
    humor_level = callback.data.split(":")[1]

    # Обновляем уровень юмора
    await update_user_settings(
        telegram_id=callback.from_user.id,
        humor_level=humor_level
    )

    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    humor_messages = {
        "serious": {
            "ru": "😐 Только факты. Без шуток.",
            "en": "😐 Facts only. No jokes."
        },
        "light": {
            "ru": "😊 Добавлю немного иронии!",
            "en": "😊 Adding some irony!"
        },
        "spicy": {
            "ru": "😈 Дерзкий OctoOwl активирован!",
            "en": "😈 Cheeky OctoOwl activated!"
        }
    }

    # Возвращаемся в главное меню с сообщением
    await callback.message.edit_text(
        humor_messages[humor_level][lang] + "\n\n" +
        get_text("welcome", lang, name=callback.from_user.first_name or "friend"),
        reply_markup=get_main_menu(lang)
    )
    await callback.answer()