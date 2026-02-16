"""
Модуль для работы с реальными футбольными API
Использует несколько источников для надежности
"""

import aiohttp
import asyncio
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta, date
import logging
from dataclasses import dataclass, asdict
import json

logger = logging.getLogger(__name__)


@dataclass
class LiveMatch:
    """Модель матча с реальными данными"""
    id: str
    home_team: str
    away_team: str
    competition: str
    kickoff_time: datetime
    status: str  # SCHEDULED, LIVE, FINISHED
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    minute: Optional[int] = None  # Для live матчей
    source: str = "unknown"  # Источник данных

    def to_dict(self) -> dict:
        data = asdict(self)
        data['kickoff_time'] = self.kickoff_time.isoformat()
        return data


class FootballDataOrgAPI:
    """
    API Football-Data.org (бесплатный план)
    Лимит: 10 запросов в минуту
    """
    BASE_URL = "https://api.football-data.org/v4"

    # Бесплатные соревнования
    COMPETITIONS = {
        'PL': 'Premier League',
        'PD': 'La Liga',
        'BL1': 'Bundesliga',
        'SA': 'Serie A',
        'FL1': 'Ligue 1',
        'CL': 'Champions League',
        'PPL': 'Primeira Liga',
        'DED': 'Eredivisie',
        'BSA': 'Brasileirão'
    }

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or "YOUR_FREE_API_KEY"  # Получить на football-data.org
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers={'X-Auth-Token': self.api_key} if self.api_key else {}
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def get_matches(self, date_from: date = None, date_to: date = None) -> List[LiveMatch]:
        """Получить матчи за период"""
        if not date_from:
            date_from = datetime.now().date()
        if not date_to:
            date_to = date_from + timedelta(days=7)

        url = f"{self.BASE_URL}/matches"
        params = {
            'dateFrom': date_from.isoformat(),
            'dateTo': date_to.isoformat()
        }

        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_matches(data.get('matches', []))
                elif response.status == 429:
                    logger.warning("Football-Data.org: Rate limit exceeded")
                    await asyncio.sleep(60)
                    return []
                else:
                    logger.error(f"Football-Data.org error: {response.status}")
                    return []
        except Exception as e:
            logger.error(f"Football-Data.org request failed: {e}")
            return []

    def _parse_matches(self, matches_data: List[Dict]) -> List[LiveMatch]:
        """Парсинг данных матчей"""
        matches = []
        for match in matches_data:
            try:
                # Проверяем, что это бесплатное соревнование
                comp_code = match.get('competition', {}).get('code')
                if comp_code not in self.COMPETITIONS:
                    continue

                status = match['status']
                if status == 'IN_PLAY':
                    status = 'LIVE'
                elif status == 'TIMED':
                    status = 'SCHEDULED'

                matches.append(LiveMatch(
                    id=f"fd_{match['id']}",
                    home_team=match['homeTeam']['name'],
                    away_team=match['awayTeam']['name'],
                    competition=match['competition']['name'],
                    kickoff_time=datetime.fromisoformat(
                        match['utcDate'].replace('Z', '+00:00')
                    ),
                    status=status,
                    home_score=match['score']['fullTime'].get('home'),
                    away_score=match['score']['fullTime'].get('away'),
                    minute=match.get('minute'),
                    source='football-data.org'
                ))
            except Exception as e:
                logger.warning(f"Failed to parse match: {e}")
        return matches


class RapidAPIFootball:
    """
    API-Football через RapidAPI
    Бесплатный план: 100 запросов в день
    """
    BASE_URL = "https://api-football-v1.p.rapidapi.com/v3"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or "YOUR_RAPIDAPI_KEY"  # Получить на rapidapi.com
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            headers={
                'X-RapidAPI-Key': self.api_key,
                'X-RapidAPI-Host': 'api-football-v1.p.rapidapi.com'
            }
        )
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def get_live_matches(self) -> List[LiveMatch]:
        """Получить live матчи"""
        url = f"{self.BASE_URL}/fixtures"
        params = {'live': 'all'}

        try:
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_matches(data.get('response', []))
                else:
                    logger.error(f"RapidAPI error: {response.status}")
                    return []
        except Exception as e:
            logger.error(f"RapidAPI request failed: {e}")
            return []

    def _parse_matches(self, fixtures: List[Dict]) -> List[LiveMatch]:
        """Парсинг данных матчей"""
        matches = []
        for fixture in fixtures[:20]:  # Лимитируем количество
            try:
                matches.append(LiveMatch(
                    id=f"ra_{fixture['fixture']['id']}",
                    home_team=fixture['teams']['home']['name'],
                    away_team=fixture['teams']['away']['name'],
                    competition=fixture['league']['name'],
                    kickoff_time=datetime.fromtimestamp(fixture['fixture']['timestamp']),
                    status='LIVE',
                    home_score=fixture['goals']['home'],
                    away_score=fixture['goals']['away'],
                    minute=fixture['fixture']['status']['elapsed'],
                    source='rapidapi'
                ))
            except Exception as e:
                logger.warning(f"Failed to parse fixture: {e}")
        return matches


class OpenLigaDB:
    """
    OpenLigaDB - бесплатный API для немецких лиг
    Без ограничений!
    """
    BASE_URL = "https://api.openligadb.de"

    def __init__(self):
        self.session = None

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    async def get_bundesliga_matches(self) -> List[LiveMatch]:
        """Получить матчи Бундеслиги"""
        # Текущий сезон
        year = datetime.now().year
        season = year if datetime.now().month >= 8 else year - 1

        url = f"{self.BASE_URL}/getmatchdata/bl1/{season}"

        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_matches(data)
                return []
        except Exception as e:
            logger.error(f"OpenLigaDB request failed: {e}")
            return []

    def _parse_matches(self, matches_data: List[Dict]) -> List[LiveMatch]:
        """Парсинг данных матчей"""
        matches = []
        for match in matches_data[:10]:  # Берем последние 10 матчей
            try:
                # Определяем статус
                if match.get('MatchIsFinished'):
                    status = 'FINISHED'
                elif match.get('MatchDateTime') and datetime.fromisoformat(
                    match['MatchDateTime'].replace('T', ' ').replace('Z', '')
                ) < datetime.now():
                    status = 'LIVE'
                else:
                    status = 'SCHEDULED'

                # Получаем счет
                goals = match.get('Goals', [])
                home_score = None
                away_score = None
                if goals:
                    last_goal = goals[-1]
                    home_score = last_goal.get('ScoreTeam1')
                    away_score = last_goal.get('ScoreTeam2')

                matches.append(LiveMatch(
                    id=f"ol_{match['MatchID']}",
                    home_team=match['Team1']['TeamName'],
                    away_team=match['Team2']['TeamName'],
                    competition='Bundesliga',
                    kickoff_time=datetime.fromisoformat(
                        match['MatchDateTime'].replace('T', ' ').replace('Z', '')
                    ),
                    status=status,
                    home_score=home_score,
                    away_score=away_score,
                    source='openligadb'
                ))
            except Exception as e:
                logger.warning(f"Failed to parse match: {e}")
        return matches


class FootballDataAggregator:
    """
    Агрегатор данных из разных источников
    """

    def __init__(self,
                 football_data_key: Optional[str] = None,
                 rapidapi_key: Optional[str] = None):
        self.football_data_key = football_data_key
        self.rapidapi_key = rapidapi_key
        self.cache = {}
        self.cache_ttl = 300  # 5 минут

    async def get_all_matches(self, use_cache: bool = True) -> List[LiveMatch]:
        """Получить матчи из всех доступных источников"""

        # Проверяем кэш
        cache_key = "all_matches"
        if use_cache and cache_key in self.cache:
            cached_time, cached_data = self.cache[cache_key]
            if (datetime.now() - cached_time).seconds < self.cache_ttl:
                logger.info("Using cached matches data")
                return cached_data

        all_matches = []
        tasks = []

        # Football-Data.org (всегда доступен с бесплатным планом)
        async with FootballDataOrgAPI(self.football_data_key) as api:
            tasks.append(api.get_matches())

        # OpenLigaDB (бесплатный, без лимитов)
        async with OpenLigaDB() as api:
            tasks.append(api.get_bundesliga_matches())

        # RapidAPI (если есть ключ)
        if self.rapidapi_key:
            async with RapidAPIFootball(self.rapidapi_key) as api:
                tasks.append(api.get_live_matches())

        # Собираем результаты
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, list):
                all_matches.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"Error fetching data: {result}")

        # Убираем дубликаты (по командам и времени)
        unique_matches = {}
        for match in all_matches:
            key = f"{match.home_team}_{match.away_team}_{match.kickoff_time.date()}"
            if key not in unique_matches:
                unique_matches[key] = match

        matches = list(unique_matches.values())

        # Сортируем по времени
        matches.sort(key=lambda x: x.kickoff_time)

        # Сохраняем в кэш
        self.cache[cache_key] = (datetime.now(), matches)

        logger.info(f"Fetched {len(matches)} unique matches from {len(set(m.source for m in matches))} sources")
        return matches

    async def get_live_matches(self) -> List[LiveMatch]:
        """Получить только live матчи"""
        all_matches = await self.get_all_matches()
        return [m for m in all_matches if m.status == 'LIVE']

    async def get_upcoming_matches(self, hours: int = 24) -> List[LiveMatch]:
        """Получить предстоящие матчи"""
        all_matches = await self.get_all_matches()
        now = datetime.now()
        cutoff = now + timedelta(hours=hours)

        return [
            m for m in all_matches
            if m.status == 'SCHEDULED' and now <= m.kickoff_time <= cutoff
        ]

    async def get_today_matches(self) -> List[LiveMatch]:
        """Получить матчи на сегодня"""
        all_matches = await self.get_all_matches()
        today = datetime.now().date()

        return [
            m for m in all_matches
            if m.kickoff_time.date() == today
        ]


# Глобальный агрегатор
aggregator = FootballDataAggregator()