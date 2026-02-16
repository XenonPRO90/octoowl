"""Обработчики команд бота"""

from .start import router as start_router
from .settings import router as settings_router
from .predictions import predictions_router

# Экспортируем все роутеры
__all__ = ["start_router", "settings_router", "predictions_router"]