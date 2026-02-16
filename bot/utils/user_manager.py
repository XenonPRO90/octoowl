"""Управление пользователями (временная заглушка)"""

from typing import Dict, Optional

# Временное хранилище пользователей в памяти
# Позже заменим на настоящую БД
USERS_STORAGE: Dict[int, dict] = {}


class UserManager:
    """Менеджер для работы с пользователями"""

    def __init__(self):
        self.storage = USERS_STORAGE

    def get_user_language(self, telegram_id: int) -> str:
        """Получить язык пользователя"""
        user = self.storage.get(telegram_id, {})
        return user.get("language", "ru")

    def get_user_humor(self, telegram_id: int) -> str:
        """Получить уровень юмора пользователя"""
        user = self.storage.get(telegram_id, {})
        return user.get("humor_level", "light")

    def update_user_settings(self, telegram_id: int, **kwargs):
        """Обновить настройки пользователя"""
        if telegram_id not in self.storage:
            self.storage[telegram_id] = {}
        self.storage[telegram_id].update(kwargs)


async def get_or_create_user(
    telegram_id: int,
    username: Optional[str] = None,
    first_name: Optional[str] = None,
    language_code: Optional[str] = None,
    referred_by: Optional[int] = None
) -> dict:
    """Получить или создать пользователя"""
    if telegram_id not in USERS_STORAGE:
        # Определяем язык по умолчанию
        lang = "ru"
        if language_code:
            if language_code.startswith("en"):
                lang = "en"

        USERS_STORAGE[telegram_id] = {
            "telegram_id": telegram_id,
            "username": username,
            "first_name": first_name,
            "language": lang,
            "humor_level": "light",
            "created_at": None,  # Добавим позже
            "referral_code": f"OWL{telegram_id:05d}",
            "referred_by": referred_by,
            "points": 100 if referred_by else 0  # Бонус за регистрацию по рефералке
        }

        # Если есть реферер, добавляем ему бонус
        if referred_by and referred_by in USERS_STORAGE:
            USERS_STORAGE[referred_by]["points"] = USERS_STORAGE[referred_by].get("points", 0) + 50

    return USERS_STORAGE[telegram_id]


async def update_user_settings(telegram_id: int, **kwargs) -> dict:
    """Обновить настройки пользователя"""
    user = await get_or_create_user(telegram_id)
    user.update(kwargs)
    return user


async def get_user_language(telegram_id: int) -> str:
    """Получить язык пользователя"""
    user = await get_or_create_user(telegram_id)
    return user.get("language", "ru")


async def get_user_humor_level(telegram_id: int) -> str:
    """Получить уровень юмора пользователя"""
    user = await get_or_create_user(telegram_id)
    return user.get("humor_level", "light")