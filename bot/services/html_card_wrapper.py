"""
Обертки для использования HTML генератора карточек в боте
"""

import io
from typing import Dict
from bot.services.html_card_generator import HTMLCardGenerator


async def generate_html_prediction_card(match_data: Dict) -> io.BytesIO:
    """
    Генерировать HTML карточку прогноза для бота

    Args:
        match_data: Словарь с данными матча

    Returns:
        BytesIO с изображением карточки
    """
    async with HTMLCardGenerator() as generator:
        return await generator.create_html_prediction_card(
            home_team=match_data['home_team'],
            away_team=match_data['away_team'],
            home_score=match_data['home_score'],
            away_score=match_data['away_score'],
            home_prob=match_data['home_prob'],
            draw_prob=match_data['draw_prob'],
            away_prob=match_data['away_prob'],
            confidence=match_data['confidence'],
            competition=match_data.get('competition', 'Футбол')
        )


async def generate_html_welcome_card(user_name: str, user_id: int) -> io.BytesIO:
    """
    Генерировать HTML карточку приветствия для бота

    Args:
        user_name: Имя пользователя
        user_id: ID пользователя

    Returns:
        BytesIO с изображением карточки
    """
    async with HTMLCardGenerator() as generator:
        return await generator.create_html_welcome_card(user_name, user_id)


async def generate_html_share_card(match_data: Dict, analysis: Dict) -> io.BytesIO:
    """
    Генерировать HTML карточку для шаринга с анализом

    Args:
        match_data: Словарь с данными матча
        analysis: Словарь с анализом 8 щупалец

    Returns:
        BytesIO с изображением карточки
    """
    # Пока используем обычную карточку прогноза
    # В будущем можно добавить специальный дизайн для шаринга
    return await generate_html_prediction_card(match_data)