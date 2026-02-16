"""Обработчики основных команд"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from bot.config_simple import get_text
from bot.keyboards import get_main_menu
from bot.utils.user_manager import get_or_create_user
# Пробуем импортировать HTML генератор, если не получится - используем старый
try:
    from bot.services.html_card_wrapper import generate_html_welcome_card
    USE_HTML_GENERATOR = True
except ImportError:
    from bot.services.modern_card_generator import generate_modern_welcome_card
    USE_HTML_GENERATOR = False
from bot.utils.timezone import format_match_time, format_match_date
import io
import tempfile
import os

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    # Проверяем наличие реферального кода
    referrer_id = None
    welcome_extra = ""

    if message.text and len(message.text.split()) > 1:
        # Извлекаем реферальный код
        ref_code = message.text.split()[1]
        if ref_code.startswith("OWL"):
            try:
                # Извлекаем ID реферера
                temp_referrer_id = int(ref_code[3:])
                if temp_referrer_id != message.from_user.id:
                    referrer_id = temp_referrer_id
                    welcome_extra = f"\n\n🎁 Ты пришёл по приглашению от пользователя {ref_code}!\n💰 +100 очков за регистрацию по реферальной ссылке!\n🤝 Твой друг тоже получит +50 очков!"
            except:
                pass

    # Получаем или создаём пользователя
    user = await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
        language_code=message.from_user.language_code,
        referred_by=referrer_id
    )

    # Определяем язык
    lang = user.get("language", "ru")

    # Генерируем карточку приветствия
    try:
        user_name = message.from_user.first_name or "друг"
        # Используем HTML генератор если доступен, иначе старый
        if USE_HTML_GENERATOR:
            welcome_card = await generate_html_welcome_card(user_name, message.from_user.id)
        else:
            import asyncio
            welcome_card = await generate_modern_welcome_card(user_name, message.from_user.id)

        # Сохраняем во временный файл
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            tmp_file.write(welcome_card.read())
            tmp_file_path = tmp_file.name

        # Отправляем карточку
        photo = FSInputFile(tmp_file_path)
        caption_text = get_text("welcome", lang, name=user_name) + welcome_extra
        await message.answer_photo(
            photo=photo,
            caption=caption_text,
            reply_markup=get_main_menu(lang)
        )

        # Удаляем временный файл
        os.unlink(tmp_file_path)
    except Exception as e:
        # Если что-то пошло не так, отправляем текстовое приветствие
        welcome_text = get_text("welcome", lang, name=message.from_user.first_name or "друг") + welcome_extra
        await message.answer(
            welcome_text,
            reply_markup=get_main_menu(lang)
        )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    # Получаем язык пользователя
    user = await get_or_create_user(telegram_id=message.from_user.id)
    lang = user.get("language", "ru")

    await message.answer(get_text("help", lang))


@router.callback_query(F.data == "action:back_to_main")
async def back_to_main(callback: CallbackQuery):
    """Возврат в главное меню"""
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    # Проверяем тип сообщения
    if callback.message.text:
        await callback.message.edit_text(
            get_text("welcome", lang, name=callback.from_user.first_name or "друг"),
            reply_markup=get_main_menu(lang)
        )
    elif callback.message.caption:
        # Если это изображение с подписью, редактируем подпись
        await callback.message.edit_caption(
            caption=get_text("welcome", lang, name=callback.from_user.first_name or "друг"),
            reply_markup=get_main_menu(lang)
        )
    else:
        # Если ничего не сработало, отправляем новое сообщение
        await callback.message.answer(
            get_text("welcome", lang, name=callback.from_user.first_name or "друг"),
            reply_markup=get_main_menu(lang)
        )
    await callback.answer()


@router.callback_query(F.data == "action:predict")
async def handle_predict(callback: CallbackQuery):
    """Обработчик выбора прогноза"""
    from bot.services import get_mock_matches, FootballAPI
    from bot.handlers.predictions import get_matches_keyboard, matches_cache
    from bot.database.sqlite_db import db
    import logging

    logger = logging.getLogger(__name__)
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    # Сначала пробуем получить реальные матчи
    matches = []
    try:
        async with FootballAPI() as api:
            real_matches = await api.get_upcoming_matches(days=3)
            if real_matches:
                matches = real_matches
                logger.info(f"Загружено {len(matches)} реальных матчей")
                # Сохраняем в кэш для последующего использования
                for match in matches:
                    matches_cache[match.id] = match
                    # Также сохраняем в БД
                    db.cache_match({
                        'id': str(match.id),
                        'home_team': match.home_team,
                        'away_team': match.away_team,
                        'competition': match.competition,
                        'kickoff_time': match.kickoff_time.isoformat(),
                        'status': match.status
                    })
    except Exception as e:
        logger.warning(f"Не удалось получить реальные матчи: {e}")

    # Если реальных нет, используем моковые
    if not matches:
        matches = await get_mock_matches()
        logger.info("Используются тестовые данные")
        # Также добавляем моковые в кэш
        for match in matches:
            matches_cache[match.id] = match

    if not matches:
        await callback.answer(get_text("no_matches", lang), show_alert=True)
        return

    # Фильтруем только предстоящие матчи
    upcoming = [m for m in matches if m.is_upcoming]

    if not upcoming:
        # Проверяем, есть ли текст в сообщении
        if callback.message.text:
            await callback.message.edit_text("😔 Сейчас нет предстоящих матчей")
        else:
            await callback.message.answer("😔 Сейчас нет предстоящих матчей")
        await callback.answer()
        return

    # Сортируем по времени
    upcoming.sort(key=lambda x: x.kickoff_time)

    text = "🔮 <b>Выбери матч для прогноза:</b>\n\n"
    text += "Ближайшие матчи:\n"

    keyboard = get_matches_keyboard(upcoming, lang)

    # Проверяем, есть ли текст в сообщении (или это изображение с подписью)
    if callback.message.text:
        await callback.message.edit_text(text, reply_markup=keyboard)
    else:
        # Если это изображение, отправляем новое сообщение
        await callback.message.answer(text, reply_markup=keyboard)

    await callback.answer()


@router.callback_query(F.data == "action:simulate")
async def handle_simulate(callback: CallbackQuery):
    """Обработчик симуляции турнира"""
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    await callback.answer(get_text("loading", lang))
    # TODO: Добавить симуляцию


@router.callback_query(F.data == "action:week_matches")
async def handle_week_matches(callback: CallbackQuery):
    """Обработчик матчей недели"""
    from bot.services import FootballAPI
    import logging
    from datetime import datetime

    logger = logging.getLogger(__name__)
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    try:
        async with FootballAPI() as api:
            matches = await api.get_upcoming_matches(days=7)

            if not matches:
                await callback.message.edit_text("😔 Нет матчей на эту неделю")
                await callback.answer()
                return

            # Группируем по дням
            text = "📅 <b>Матчи на неделю:</b>\n\n"
            current_date = None

            for match in matches[:30]:  # Максимум 30 матчей
                match_date = match.kickoff_time.date()
                if match_date != current_date:
                    current_date = match_date
                    text += f"\n<b>{match_date.strftime('%d %B')}:</b>\n"

                time_str = format_match_time(match.kickoff_time, show_date=False)
                text += f"⚽ {time_str} - {match.home_team} vs {match.away_team}\n"
                text += f"   🏆 {match.competition}\n"

            # Добавляем кнопку назад
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="◀️ Назад", callback_data="action:back_to_main")]
            ])

            await callback.message.edit_text(text, reply_markup=keyboard)
            await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка получения матчей недели: {e}")
        await callback.answer("Ошибка получения данных", show_alert=True)


@router.callback_query(F.data == "action:top_leagues")
async def handle_top_leagues(callback: CallbackQuery):
    """Обработчик топ лиг"""
    from bot.services import FootballAPI
    import logging

    logger = logging.getLogger(__name__)
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    try:
        async with FootballAPI() as api:
            # Получаем матчи топ-лиг
            matches = await api.get_upcoming_matches(days=3)

            if not matches:
                await callback.message.edit_text("😔 Нет матчей топ-лиг")
                await callback.answer()
                return

            # Группируем по лигам
            leagues = {}
            for match in matches:
                if match.competition not in leagues:
                    leagues[match.competition] = []
                leagues[match.competition].append(match)

            text = "🏆 <b>Матчи топ-лиг:</b>\n\n"

            # Сортируем лиги по приоритету
            priority_leagues = ['Premier League', 'La Liga', 'Serie A', 'Bundesliga', 'Ligue 1']
            sorted_leagues = sorted(leagues.keys(), key=lambda x: priority_leagues.index(x) if x in priority_leagues else 999)

            for league in sorted_leagues[:5]:  # Максимум 5 лиг
                text += f"<b>🏆 {league}:</b>\n"
                for match in leagues[league][:3]:  # До 3 матчей на лигу
                    time_str = format_match_time(match.kickoff_time, show_date=True)
                    text += f"  ⚽ {time_str} - {match.home_team} vs {match.away_team}\n"
                text += "\n"

            # Добавляем кнопки
            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔮 Сделать прогноз", callback_data="action:predict")],
                [InlineKeyboardButton(text="◀️ Назад", callback_data="action:back_to_main")]
            ])

            await callback.message.edit_text(text, reply_markup=keyboard)
            await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка получения топ-лиг: {e}")
        await callback.answer("Ошибка получения данных", show_alert=True)


@router.callback_query(F.data == "action:leaderboard")
async def handle_leaderboard(callback: CallbackQuery):
    """Обработчик таблицы лидеров"""
    from bot.database.sqlite_db import db

    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    # Получаем таблицу лидеров из БД
    leaderboard = db.get_leaderboard(limit=10)

    if not leaderboard:
        await callback.answer("🏆 Таблица лидеров пока пуста!", show_alert=True)
        return

    text = "🏆 <b>Таблица лидеров OctoOwl:</b>\n\n"
    medals = ["🥇", "🥈", "🥉"]

    for i, user_data in enumerate(leaderboard):
        position = i + 1
        medal = medals[i] if i < 3 else f"{position}."

        name = user_data['first_name'] or user_data['username'] or "Аноним"
        points = user_data['points']
        accuracy = user_data['accuracy']

        text += f"{medal} <b>{name}</b>\n"
        text += f"   💎 {points} очков | 🎯 {accuracy:.0f}%\n\n"

    # Добавляем кнопку назад
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="action:back_to_main")]
    ])

    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data == "action:invite")
async def handle_invite(callback: CallbackQuery):
    """Обработчик приглашения друзей"""
    user = await get_or_create_user(telegram_id=callback.from_user.id)
    lang = user.get("language", "ru")

    # Генерируем реферальный код
    ref_code = f"OWL{callback.from_user.id:05d}"

    invite_text = f"""
🦉🐙 Присоединяйся к OctoOwl!

Самый точный и весёлый предсказатель футбола!

Твой код: {ref_code}
👉 @OctoOwlBot?start={ref_code}
    """

    await callback.message.answer(invite_text)
    await callback.answer()