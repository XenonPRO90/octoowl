"""Хендлеры для прогнозов с реальными данными"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime
import logging

from bot.config_simple import get_text
from bot.services.football_api import FootballAPI
from bot.services.prediction_model import PredictionModel
from bot.database.sqlite_db import db
from bot.utils.timezone import format_match_time, format_match_date

logger = logging.getLogger(__name__)

# Создаем роутер
live_router = Router()

# Инициализируем модель предсказаний
prediction_model = PredictionModel()


@live_router.message(Command("live"))
async def cmd_live_matches(message: Message):
    """Показать реальные матчи из API"""
    user = db.get_or_create_user(
        message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )

    await message.answer("🐙 Получаю данные о матчах...")

    try:
        # Используем API с вашим ключом
        async with FootballAPI() as api:
            # Получаем матчи на неделю вперед
            matches = await api.get_upcoming_matches(days=7)

            if not matches:
                await message.answer(
                    "😔 Сейчас нет предстоящих матчей в топ-лигах.\n"
                    "Попробуйте позже!"
                )
                return

            # Группируем по дням
            matches_by_date = {}
            for match in matches[:20]:  # Ограничиваем 20 матчами
                date_key = match.kickoff_time.date()
                if date_key not in matches_by_date:
                    matches_by_date[date_key] = []
                matches_by_date[date_key].append(match)

            # Формируем текст
            text = "⚽ <b>Предстоящие матчи топ-лиг:</b>\n\n"

            for date, date_matches in sorted(matches_by_date.items())[:3]:  # Показываем 3 дня
                date_str = date.strftime("%d %B")
                text += f"📅 <b>{date_str}</b>\n"

                for match in date_matches[:5]:  # До 5 матчей в день
                    time_str = format_match_time(match.kickoff_time, show_date=False)
                    text += f"  {time_str} - {match.home_team} vs {match.away_team}\n"
                    text += f"  🏆 {match.competition}\n\n"

            text += "\n💡 Используйте /predict для прогноза на эти матчи!"

            # Добавляем кнопку для прогноза
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="🔮 Сделать прогноз",
                    callback_data="action:predict"
                )]
            ])

            await message.answer(text, reply_markup=keyboard)

            # Сохраняем матчи в кэш
            for match in matches[:10]:
                db.cache_match({
                    'id': f"api_{match.id}",
                    'home_team': match.home_team,
                    'away_team': match.away_team,
                    'competition': match.competition,
                    'kickoff_time': match.kickoff_time.isoformat(),
                    'status': match.status
                })

    except Exception as e:
        logger.error(f"Error fetching live matches: {e}")
        await message.answer(
            "😵 Не удалось получить данные о матчах.\n"
            "Попробуйте позже или используйте /predict для тестовых матчей."
        )


@live_router.message(Command("stats"))
async def cmd_user_stats(message: Message):
    """Показать статистику пользователя"""
    stats = db.get_user_stats(message.from_user.id)

    if not stats:
        await message.answer("У вас пока нет статистики. Сделайте первый прогноз!")
        return

    # Расчет точности
    accuracy = 0
    if stats['predictions_total'] > 0:
        accuracy = (stats['predictions_correct'] / stats['predictions_total']) * 100

    # Определяем уровень
    level_names = [
        (0, "🥚 Икринка"),
        (100, "🐙 Малек"),
        (250, "🦑 Кальмарчик"),
        (500, "🐙 Осьминожек"),
        (1000, "🦉 Совенок"),
        (2000, "🎓 Студент"),
        (3500, "🔮 Предсказатель"),
        (5000, "🧙 Мудрец"),
    ]

    current_level = level_names[0][1]
    for points_threshold, level_name in level_names:
        if stats['points'] >= points_threshold:
            current_level = level_name

    text = f"📊 <b>Ваша статистика</b>\n\n"
    text += f"👤 {message.from_user.first_name or 'Пользователь'}\n"
    text += f"📈 Уровень: {current_level}\n"
    text += f"💎 Очки: {stats['points']}\n\n"

    text += f"🎯 <b>Прогнозы:</b>\n"
    text += f"├ Всего: {stats['predictions_total']}\n"
    text += f"├ Правильных: {stats['predictions_correct']}\n"
    text += f"├ Точность: {accuracy:.1f}%\n"
    text += f"├ Текущая серия: {stats['current_streak']}🔥\n"
    text += f"└ Лучшая серия: {stats['best_streak']}🏆\n\n"

    # Достижения
    achievements = db.get_user_achievements(message.from_user.id)
    if achievements:
        text += f"🏅 Достижений: {len(achievements)}\n"

    await message.answer(text)


@live_router.message(Command("top"))
async def cmd_leaderboard(message: Message):
    """Показать таблицу лидеров"""
    leaderboard = db.get_leaderboard(limit=10)

    if not leaderboard:
        await message.answer("Таблица лидеров пока пуста. Будьте первым!")
        return

    text = "🏆 <b>Таблица лидеров</b>\n\n"

    medals = ["🥇", "🥈", "🥉"]

    for i, user in enumerate(leaderboard):
        position = i + 1
        medal = medals[i] if i < 3 else f"{position}."

        name = user['first_name'] or user['username'] or "Аноним"
        accuracy = user['accuracy'] if user['accuracy'] else 0

        text += f"{medal} {name}\n"
        text += f"   💎 {user['points']} очков | 🎯 {accuracy:.0f}%\n\n"

    # Позиция текущего пользователя
    user_stats = db.get_user_stats(message.from_user.id)
    if user_stats:
        text += f"\n📍 Ваша позиция: {user_stats.get('position', '???')}"

    await message.answer(text)


@live_router.callback_query(F.data.startswith("save_prediction:"))
async def save_prediction(callback: CallbackQuery):
    """Сохранить прогноз в БД"""
    # Парсим данные
    data_parts = callback.data.split(":")
    if len(data_parts) < 4:
        await callback.answer("Ошибка данных")
        return

    match_id = data_parts[1]
    predicted_outcome = data_parts[2]  # HOME, DRAW, AWAY
    confidence = float(data_parts[3]) if len(data_parts) > 3 else 0.5

    # Получаем пользователя
    user = db.get_or_create_user(callback.from_user.id)

    # Сохраняем прогноз
    success = db.save_prediction(
        user['id'],
        match_id,
        {
            'home_team': 'Team A',  # Заменить реальными данными
            'away_team': 'Team B',
            'predicted_outcome': predicted_outcome,
            'confidence': confidence
        }
    )

    if success:
        # Добавляем очки за прогноз
        db.add_points(callback.from_user.id, 5)  # 5 очков за каждый прогноз

        await callback.answer("✅ Прогноз сохранен! +5 очков", show_alert=True)

        # Проверяем достижения
        achievements = db.get_user_achievements(callback.from_user.id)
        if len(achievements) == 0:
            # Первый прогноз!
            db.unlock_achievement(callback.from_user.id, 'first_prediction')
            await callback.message.answer(
                "🎯 <b>Достижение разблокировано!</b>\n"
                "Первый шаг - сделан первый прогноз!\n"
                "+10 очков"
            )
            db.add_points(callback.from_user.id, 10)
    else:
        await callback.answer("❌ Не удалось сохранить прогноз", show_alert=True)


# Экспортируем роутер
__all__ = ['live_router']