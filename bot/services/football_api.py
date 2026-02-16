"""
Модуль для работы с Football-Data.org API
Бесплатный план позволяет 10 запросов в минуту
"""

import aiohttp
import asyncio
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Match:
    """Модель матча"""
    id: int
    home_team: str
    away_team: str
    competition: str
    kickoff_time: datetime
    status: str
    home_score: Optional[int] = None
    away_score: Optional[int] = None

    @property
    def is_finished(self) -> bool:
        return self.status == 'FINISHED'

    @property
    def is_live(self) -> bool:
        return self.status in ['IN_PLAY', 'PAUSED']

    @property
    def is_upcoming(self) -> bool:
        return self.status in ['SCHEDULED', 'TIMED']


class FootballAPI:
    """Класс для работы с Football-Data.org API"""

    BASE_URL = "https://api.football-data.org/v4"

    # Бесплатные лиги в API
    FREE_COMPETITIONS = {
        'PL': 'Premier League',
        'PD': 'La Liga',
        'SA': 'Serie A',
        'BL1': 'Bundesliga',
        'FL1': 'Ligue 1',
        'CL': 'Champions League',
        'ELC': 'Championship',
        'PPL': 'Primeira Liga',
        'DED': 'Eredivisie',
        'BSA': 'Brasileirão',
        'WC': 'World Cup',
        'EC': 'European Championship'
    }

    def __init__(self, api_key: Optional[str] = None):
        """
        Инициализация API клиента
        api_key: ключ API (опционально для бесплатного плана)
        """
        # Используем ключ из окружения, если не передан
        import os
        self.api_key = api_key or os.getenv('FOOTBALL_DATA_API_KEY', '87889d70029d451a93fa4a9a8b3227cc')
        self.session = None
        self.headers = {
            'X-Auth-Token': self.api_key
        } if self.api_key else {}

    async def __aenter__(self):
        # Исправляем SSL для macOS
        import ssl
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        connector = aiohttp.TCPConnector(ssl=ssl_context)
        self.session = aiohttp.ClientSession(connector=connector, headers=self.headers)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def _make_request(self, endpoint: str) -> Dict:
        """Выполнение запроса к API"""
        if not self.session:
            self.session = aiohttp.ClientSession()

        url = f"{self.BASE_URL}{endpoint}"

        try:
            async with self.session.get(url, headers=self.headers) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 429:
                    # Rate limit exceeded
                    logger.warning("API rate limit exceeded, waiting...")
                    await asyncio.sleep(60)
                    return await self._make_request(endpoint)
                else:
                    logger.error(f"API error: {response.status}")
                    return {}
        except Exception as e:
            logger.error(f"Request failed: {e}")
            return {}

    async def get_today_matches(self) -> List[Match]:
        """Получить матчи на сегодня"""
        today = datetime.now().date()
        return await self.get_matches_by_date(today)

    async def get_matches_by_date(self, date) -> List[Match]:
        """Получить матчи на конкретную дату"""
        date_str = date.strftime('%Y-%m-%d')
        endpoint = f"/matches?date={date_str}"

        data = await self._make_request(endpoint)
        return self._parse_matches(data.get('matches', []))

    async def get_upcoming_matches(self, days: int = 7) -> List[Match]:
        """Получить предстоящие матчи"""
        date_from = datetime.now().date()
        date_to = date_from + timedelta(days=days)

        endpoint = f"/matches?dateFrom={date_from}&dateTo={date_to}"
        data = await self._make_request(endpoint)

        return self._parse_matches(data.get('matches', []))

    async def get_competition_matches(self, competition_code: str) -> List[Match]:
        """Получить матчи конкретной лиги"""
        endpoint = f"/competitions/{competition_code}/matches"
        data = await self._make_request(endpoint)

        return self._parse_matches(data.get('matches', []))

    async def get_team_matches(self, team_id: int) -> List[Match]:
        """Получить матчи конкретной команды"""
        endpoint = f"/teams/{team_id}/matches"
        data = await self._make_request(endpoint)

        return self._parse_matches(data.get('matches', []))

    def _parse_matches(self, matches_data: List[Dict]) -> List[Match]:
        """Парсинг данных матчей"""
        matches = []

        for match_data in matches_data:
            try:
                # Проверяем, что матч из бесплатных лиг
                competition = match_data.get('competition', {})
                if competition.get('code') not in self.FREE_COMPETITIONS:
                    continue

                match = Match(
                    id=match_data['id'],
                    home_team=match_data['homeTeam']['name'],
                    away_team=match_data['awayTeam']['name'],
                    competition=competition.get('name', 'Unknown'),
                    kickoff_time=datetime.fromisoformat(
                        match_data['utcDate'].replace('Z', '+00:00')
                    ),
                    status=match_data['status'],
                    home_score=match_data['score']['fullTime']['home'],
                    away_score=match_data['score']['fullTime']['away']
                )
                matches.append(match)
            except Exception as e:
                logger.warning(f"Failed to parse match: {e}")
                continue

        return matches


# Мок данные для тестирования без API
MOCK_MATCHES = [
    Match(
        id=1,
        home_team="Manchester City",
        away_team="Arsenal",
        competition="Premier League",
        kickoff_time=datetime.now() + timedelta(hours=3),
        status="SCHEDULED"
    ),
    Match(
        id=2,
        home_team="Real Madrid",
        away_team="Barcelona",
        competition="La Liga",
        kickoff_time=datetime.now() + timedelta(days=1),
        status="SCHEDULED"
    ),
    Match(
        id=3,
        home_team="Bayern Munich",
        away_team="Borussia Dortmund",
        competition="Bundesliga",
        kickoff_time=datetime.now() + timedelta(days=2),
        status="SCHEDULED"
    ),
    Match(
        id=4,
        home_team="Liverpool",
        away_team="Chelsea",
        competition="Premier League",
        kickoff_time=datetime.now() + timedelta(hours=5),
        status="SCHEDULED"
    ),
    Match(
        id=5,
        home_team="PSG",
        away_team="Marseille",
        competition="Ligue 1",
        kickoff_time=datetime.now() + timedelta(days=1, hours=2),
        status="SCHEDULED"
    )
]


async def get_mock_matches() -> List[Match]:
    """Получить моковые матчи для тестирования"""
    return MOCK_MATCHES