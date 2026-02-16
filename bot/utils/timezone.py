"""Утилиты для работы с часовыми поясами"""

from datetime import datetime
import pytz

# Московское время
MSK_TZ = pytz.timezone('Europe/Moscow')

def to_moscow_time(dt: datetime) -> datetime:
    """Конвертирует datetime в московское время

    Args:
        dt: datetime объект (может быть с любым часовым поясом или naive)

    Returns:
        datetime в московском времени
    """
    if dt.tzinfo is None:
        # Если нет tzinfo, считаем что это UTC
        dt = pytz.UTC.localize(dt)
    elif dt.tzinfo != pytz.UTC:
        # Если не UTC, сначала конвертируем в UTC
        dt = dt.astimezone(pytz.UTC)

    # Конвертируем в московское время
    return dt.astimezone(MSK_TZ)

def format_match_time(dt: datetime, show_date: bool = True) -> str:
    """Форматирует время матча в московском времени

    Args:
        dt: datetime объект
        show_date: показывать ли дату

    Returns:
        Отформатированная строка времени
    """
    moscow_dt = to_moscow_time(dt)

    if show_date:
        return moscow_dt.strftime("%d.%m %H:%M МСК")
    else:
        return moscow_dt.strftime("%H:%M МСК")

def format_match_date(dt: datetime) -> str:
    """Форматирует дату матча в московском времени

    Args:
        dt: datetime объект

    Returns:
        Отформатированная строка даты
    """
    moscow_dt = to_moscow_time(dt)
    return moscow_dt.strftime("%d %B")