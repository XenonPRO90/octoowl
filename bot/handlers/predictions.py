"""Хендлеры для прогнозов на матчи"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta
import random
import logging
import tempfile
import os

logger = logging.getLogger(__name__)

from bot.config_simple import get_text, settings
from bot.services import get_mock_matches, PredictionModel
from bot.utils.user_manager import UserManager
from bot.database.sqlite_db import db
# Пробуем импортировать HTML генератор, если не получится - используем старый
try:
    from bot.services.html_card_wrapper import generate_html_prediction_card, generate_html_welcome_card, generate_html_share_card
    USE_HTML_GENERATOR = True
except ImportError:
    from bot.services.modern_card_generator import generate_modern_prediction_card, generate_modern_share_card
    USE_HTML_GENERATOR = False
from bot.utils.timezone import format_match_time, to_moscow_time

# Создаем роутер
predictions_router = Router()

# Инициализируем модель предсказаний
prediction_model = PredictionModel()
user_manager = UserManager()

# Кэш для матчей (чтобы не терять их между запросами)
matches_cache = {}


def get_humor_text(level: str, texts: dict) -> str:
    """Получить текст в зависимости от уровня юмора"""
    return texts.get(level, texts['light'])


def format_match_prediction(match, prediction, humor_level: str = 'light') -> str:
    """Форматировать прогноз матча"""

    # Время матча в московском времени
    match_time = format_match_time(match.kickoff_time, show_date=True)

    # Заголовок
    text = f"🔮 <b>Прогноз OctoOwl</b>\n\n"
    text += f"⚽ <b>{match.home_team} — {match.away_team}</b>\n"
    text += f"🏆 {match.competition}\n"
    text += f"📅 {match_time}\n\n"

    # Вероятности
    text += "📊 <b>Вероятности:</b>\n"
    text += f"🏠 Победа {match.home_team}: {prediction.home_win*100:.1f}%\n"
    text += f"🤝 Ничья: {prediction.draw*100:.1f}%\n"
    text += f"✈️ Победа {match.away_team}: {prediction.away_win*100:.1f}%\n\n"

    # Предсказанный счет
    text += f"🎯 <b>Прогноз счёта:</b> {prediction.predicted_score[0]}:{prediction.predicted_score[1]}\n"
    text += f"💫 <b>Уверенность:</b> {'⭐' * int(prediction.confidence * 5)}\n\n"

    # Вердикт
    verdict = prediction.get_verdict(match.home_team, match.away_team)
    text += f"📝 <b>Вердикт:</b> {verdict}\n\n"

    # Добавляем фирменный юмор в зависимости от уровня
    humor_texts = {
        'serious': "",
        'light': f"💭 <i>«Мои 8 щупалец проанализировали все факторы!»</i>",
        'spicy': random.choice([
            f"😈 <i>«{match.away_team}? Их шансы как у кальмара против акулы!»</i>",
            f"🔥 <i>«{match.home_team} разнесут их как цунами!»</i>",
            f"🎰 <i>«Ставлю все свои чернила на этот прогноз!»</i>",
            f"🦑 <i>«Моя сова-интуиция кричит: это будет жарко!»</i>"
        ])
    }

    humor = get_humor_text(humor_level, humor_texts)
    if humor:
        text += f"\n{humor}"

    return text


async def format_8_tentacles_analysis(home_team: str, away_team: str, competition: str = None, humor_level: str = 'light') -> str:
    """Форматировать анализ 8 щупалец (фирменная фишка) с реальными данными"""

    factors = await prediction_model.get_analysis_factors(home_team, away_team, competition)

    text = f"🐙 <b>Анализ матча 8 щупальцами OctoOwl:</b>\n"
    text += f"⚽ <b>{home_team} vs {away_team}</b>\n\n"

    for i, (factor, value) in enumerate(factors.items(), 1):
        text += f"<b>Щупальце #{i}</b> {factor}:\n"
        text += f"└ {value}\n\n"

    # Добавляем юмор
    humor_texts = {
        'serious': "",
        'light': "🦉 <i>Мудрость совы + 8 щупалец = идеальный прогноз!</i>",
        'spicy': "🔥 <i>Даже Нострадамус завидует моим щупальцам!</i>"
    }

    humor = get_humor_text(humor_level, humor_texts)
    if humor:
        text += f"\n{humor}"

    return text


def get_matches_keyboard(matches, lang: str = "ru") -> InlineKeyboardMarkup:
    """Создать клавиатуру с матчами"""
    buttons = []

    for match in matches[:5]:  # Максимум 5 матчей
        match_time = format_match_time(match.kickoff_time, show_date=False)
        button_text = f"⚽ {match.home_team} - {match.away_team} ({match_time})"
        buttons.append([
            InlineKeyboardButton(
                text=button_text,
                callback_data=f"predict:match:{match.id}"
            )
        ])

    # Кнопка "Назад"
    buttons.append([
        InlineKeyboardButton(
            text=get_text("back", lang),
            callback_data="action:back_to_main"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


@predictions_router.message(Command("predict"))
async def cmd_predict(message: Message):
    """Команда /predict - прогноз на матч"""
    user_id = message.from_user.id
    lang = user_manager.get_user_language(user_id)

    # Сначала пробуем получить реальные матчи
    matches = []
    try:
        from bot.services import FootballAPI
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
        await message.answer(get_text("no_matches", lang))
        return

    # Фильтруем только предстоящие матчи
    upcoming = [m for m in matches if m.is_upcoming]

    if not upcoming:
        await message.answer("😔 Сейчас нет предстоящих матчей")
        return

    # Сортируем по времени
    upcoming.sort(key=lambda x: x.kickoff_time)

    text = "🔮 <b>Выбери матч для прогноза:</b>\n\n"
    text += "Ближайшие матчи:\n"

    keyboard = get_matches_keyboard(upcoming, lang)
    await message.answer(text, reply_markup=keyboard)


@predictions_router.callback_query(F.data.startswith("predict:match:"))
async def predict_match(callback: CallbackQuery):
    """Показать прогноз на выбранный матч"""
    user_id = callback.from_user.id
    lang = user_manager.get_user_language(user_id)
    humor_level = user_manager.get_user_humor(user_id)

    # Получаем ID матча
    match_id = int(callback.data.split(":")[-1])

    # Сначала ищем в кэше
    match = matches_cache.get(match_id)

    # Если нет в кэше, пробуем получить из БД или моковых данных
    if not match:
        matches = await get_mock_matches()
        match = next((m for m in matches if m.id == match_id), None)

    if not match:
        await callback.answer("Матч не найден")
        return

    # Проверяем, откуда пришёл запрос - если из анализа 8 щупалец, не показываем загрузку
    # Также проверяем, что у сообщения есть текст (не фото)
    if callback.message.text and "Анализ 8 щупалец" not in callback.message.text:
        # Показываем загрузку только для первого входа
        await callback.message.edit_text(
            "🐙 <i>Мои щупальца анализируют данные...</i>"
        )

    # Получаем предсказание с датой для детерминированности
    # Используем kickoff_time для генерации стабильного предсказания
    match_date = match.kickoff_time.date().isoformat() if hasattr(match, 'kickoff_time') else None
    prediction = prediction_model.predict_match(
        match.home_team,
        match.away_team,
        match.competition,
        match_date=match_date
    )

    # Генерируем карточку прогноза
    try:
        match_data = {
            'home_team': match.home_team,
            'away_team': match.away_team,
            'home_score': prediction.predicted_score[0],
            'away_score': prediction.predicted_score[1],
            'home_prob': prediction.home_win,
            'draw_prob': prediction.draw,
            'away_prob': prediction.away_win,
            'confidence': prediction.confidence,
            'competition': match.competition
        }

        # Используем HTML генератор если доступен, иначе старый
        if USE_HTML_GENERATOR:
            prediction_card = await generate_html_prediction_card(match_data)
        else:
            prediction_card = await generate_modern_prediction_card(match_data)

        # Сохраняем во временный файл
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            tmp_file.write(prediction_card.read())
            tmp_file_path = tmp_file.name

        # Если сообщение уже с картинкой или из анализа, удаляем и создаём новое
        # Иначе просто удаляем для первого показа
        await callback.message.delete()

        # Форматируем текст
        text = format_match_prediction(match, prediction, humor_level)

        # Клавиатура с дополнительными опциями
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🐙 Анализ 8 щупалец",
                    callback_data=f"predict:tentacles:{match_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📤 Поделиться",
                    callback_data=f"predict:share:{match_id}"
                ),
                InlineKeyboardButton(
                    text="🔄 Другой матч",
                    callback_data="action:predict"
                )
            ],
            [
                InlineKeyboardButton(
                    text=get_text("back", lang),
                    callback_data="action:back_to_main"
                )
            ]
        ])

        photo = FSInputFile(tmp_file_path)
        await callback.message.answer_photo(
            photo=photo,
            caption=text,
            reply_markup=keyboard
        )

        # Удаляем временный файл
        os.unlink(tmp_file_path)
    except Exception as e:
        logger.error(f"Ошибка генерации карточки: {e}")
        # Если что-то пошло не так, отправляем текстовый прогноз
        text = format_match_prediction(match, prediction, humor_level)

        # Клавиатура с дополнительными опциями
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🐙 Анализ 8 щупалец",
                    callback_data=f"predict:tentacles:{match_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📤 Поделиться",
                    callback_data=f"predict:share:{match_id}"
                ),
                InlineKeyboardButton(
                    text="🔄 Другой матч",
                    callback_data="action:predict"
                )
            ],
            [
                InlineKeyboardButton(
                    text=get_text("back", lang),
                    callback_data="action:back_to_main"
                )
            ]
        ])

        await callback.message.edit_text(text, reply_markup=keyboard)

    await callback.answer()


@predictions_router.callback_query(F.data.startswith("predict:tentacles:"))
async def show_tentacles_analysis(callback: CallbackQuery):
    """Показать анализ 8 щупалец с реальными данными"""
    user_id = callback.from_user.id
    lang = user_manager.get_user_language(user_id)
    humor_level = user_manager.get_user_humor(user_id)

    # Получаем ID матча
    match_id = int(callback.data.split(":")[-1])

    # Сначала ищем в кэше
    match = matches_cache.get(match_id)

    # Если нет в кэше, пробуем получить из моковых данных
    if not match:
        matches = await get_mock_matches()
        match = next((m for m in matches if m.id == match_id), None)

    if not match:
        await callback.answer("Матч не найден")
        return

    # Показываем индикатор загрузки
    await callback.answer("🐙 Анализирую данные всеми щупальцами...")

    # Форматируем анализ с реальными данными
    text = await format_8_tentacles_analysis(
        match.home_team,
        match.away_team,
        match.competition,
        humor_level
    )

    # Клавиатура
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="◀️ Назад к прогнозу",
                callback_data=f"predict:match:{match_id}"
            )
        ]
    ])

    # Проверяем, есть ли текст в сообщении (или это изображение с подписью)
    if callback.message.text:
        await callback.message.edit_text(text, reply_markup=keyboard)
    else:
        # Если это изображение с подписью, отправляем новое сообщение
        # так как текст анализа слишком длинный для caption (макс 1024 символа)
        await callback.message.answer(text, reply_markup=keyboard)

    await callback.answer()


@predictions_router.callback_query(F.data.startswith("predict:share:"))
async def share_prediction(callback: CallbackQuery):
    """Поделиться прогнозом"""
    user_id = callback.from_user.id

    # Получаем ID матча
    match_id = int(callback.data.split(":")[-1])

    # Сначала ищем в кэше
    match = matches_cache.get(match_id)

    # Если нет в кэше, пробуем получить из моковых данных
    if not match:
        matches = await get_mock_matches()
        match = next((m for m in matches if m.id == match_id), None)

    if not match:
        await callback.answer("Матч не найден")
        return

    # Получаем прогноз для этого матча
    match_date = match.kickoff_time.date().isoformat() if hasattr(match, 'kickoff_time') else None
    prediction = prediction_model.predict_match(
        match.home_team,
        match.away_team,
        match.competition,
        match_date=match_date
    )

    try:
        # Генерируем карточку для шаринга
        match_data = {
            'home_team': match.home_team,
            'away_team': match.away_team,
            'home_score': prediction.predicted_score[0],
            'away_score': prediction.predicted_score[1]
        }

        # Получаем анализ для карточки (используем синхронную версию для совместимости)
        analysis = prediction_model.get_analysis_factors_sync(match.home_team, match.away_team)

        # Используем HTML генератор если доступен, иначе старый
        if USE_HTML_GENERATOR:
            share_card = await generate_html_share_card(match_data, analysis)
        else:
            share_card = await generate_modern_share_card(match_data, analysis)

        # Сохраняем во временный файл
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp_file:
            tmp_file.write(share_card.read())
            tmp_file_path = tmp_file.name

        # Создаем текст для шаринга
        share_text = f"""
🔮 Мой прогноз от @OctoOwlBot

{match.home_team} — {match.away_team}
Счет: {prediction.predicted_score[0]}:{prediction.predicted_score[1]}

🐙 8 щупалец OctoOwl проанализировали все факторы!

Получи свой прогноз: @OctoOwlBot
#OctoOwl #Прогноз #{match.home_team.replace(' ', '')} #{match.away_team.replace(' ', '')}
        """

        # Отправляем карточку
        photo = FSInputFile(tmp_file_path)
        await callback.message.answer_photo(
            photo=photo,
            caption=share_text
        )

        # Удаляем временный файл
        os.unlink(tmp_file_path)

        await callback.answer("📤 Карточка готова! Поделись с друзьями!")
    except Exception as e:
        logger.error(f"Ошибка генерации карточки для шаринга: {e}")
        # Если что-то пошло не так, отправляем текст
        share_text = f"""
🔮 Прогноз от @OctoOwlBot

{match.home_team} — {match.away_team}

Мой прогноз: {prediction.predicted_score[0]}:{prediction.predicted_score[1]}

Получи свой прогноз: @OctoOwlBot
#OctoOwl #Прогноз #Футбол
        """
        await callback.message.answer(share_text)
        await callback.answer("📤 Скопируй сообщение и поделись!")


@predictions_router.message(Command("today"))
async def cmd_today_matches(message: Message):
    """Команда /today - матчи на сегодня"""
    user_id = message.from_user.id
    lang = user_manager.get_user_language(user_id)

    # Сначала пробуем получить реальные матчи
    matches = []
    try:
        from bot.services import FootballAPI
        async with FootballAPI() as api:
            matches = await api.get_today_matches()
            if matches:
                logger.info(f"Загружено {len(matches)} реальных матчей на сегодня")
    except Exception as e:
        logger.warning(f"Не удалось получить реальные матчи: {e}")

    # Если реальных нет, используем моковые
    if not matches:
        matches = await get_mock_matches()
        today = datetime.now().date()
        # Фильтруем матчи на сегодня
        matches = [
            m for m in matches
            if m.kickoff_time.date() == today
        ]

    if not matches:
        await message.answer("📅 На сегодня матчей нет")
        return

    text = "📅 <b>Матчи на сегодня:</b>\n\n"

    for match in matches[:10]:  # Ограничиваем 10 матчами
        match_time = format_match_time(match.kickoff_time, show_date=False)
        text += f"⚽ {match_time} — <b>{match.home_team}</b> vs <b>{match.away_team}</b>\n"
        text += f"   🏆 {match.competition}\n\n"

    text += "\n💡 Используй /predict для получения прогноза!"

    await message.answer(text)


# Экспортируем роутер
__all__ = ['predictions_router']