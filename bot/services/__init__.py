"""Сервисы бота"""

from .football_api import FootballAPI, Match, get_mock_matches
from .prediction_model import PredictionModel, Prediction

__all__ = [
    'FootballAPI',
    'Match',
    'get_mock_matches',
    'PredictionModel',
    'Prediction'
]