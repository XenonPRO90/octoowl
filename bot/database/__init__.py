"""
Модуль базы данных
"""

# Экспортируем только SQLite версию БД
from .sqlite_db import db

__all__ = ["db"]