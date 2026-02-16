"""
Интеграция нескольких бесплатных футбольных API для стабильных данных
"""

import aiohttp
import asyncio
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging
import json

logger = logging.getLogger(__name__)

class MultiAPIFetcher:
    """Получение данных из нескольких источников для надёжности"""

    def __init__(self):
        self.apis = {
            "thesportsdb": {
                "base_url": "https://www.thesportsdb.com/api/v1/json/3",
                "key": None,  # Бесплатный API
                "limits": None  # Без лимитов
            },
            "openligadb": {
                "base_url": "https://api.openligadb.de",
                "key": None,  # Бесплатный API
                "limits": None  # Без лимитов
            },
            "api-sports": {
                "base_url": "https://v3.football.api-sports.io",
                "key": "demo",  # Демо ключ для тестов
                "limits": 100  # 100 запросов в день
            }
        }
        self.session: Optional[aiohttp.ClientSession] = None
        self._cache = {}
        self._cache_time = {}
        self.cache_duration = 3600  # 1 час

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def _is_cache_valid(self, key: str) -> bool:
        """Проверка валидности кэша"""
        if key not in self._cache_time:
            return False
        return (datetime.now() - self._cache_time[key]).seconds < self.cache_duration

    async def get_team_logos(self, team_name: str) -> Optional[str]:
        """Получить логотип команды из TheSportsDB"""
        cache_key = f"logo_{team_name}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            url = f"{self.apis['thesportsdb']['base_url']}/searchteams.php"
            params = {"t": team_name}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    teams = data.get("teams", [])

                    if teams and len(teams) > 0:
                        logo_url = teams[0].get("strTeamBadge")
                        self._cache[cache_key] = logo_url
                        self._cache_time[cache_key] = datetime.now()
                        return logo_url

        except Exception as e:
            logger.error(f"Ошибка получения логотипа для {team_name}: {e}")

        return None

    async def get_team_details_thesportsdb(self, team_name: str) -> Dict:
        """Получить детали команды из TheSportsDB"""
        cache_key = f"team_details_tsdb_{team_name}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            url = f"{self.apis['thesportsdb']['base_url']}/searchteams.php"
            params = {"t": team_name}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    teams = data.get("teams", [])

                    if teams and len(teams) > 0:
                        team = teams[0]
                        result = {
                            "name": team.get("strTeam"),
                            "alternate_name": team.get("strAlternate"),
                            "stadium": team.get("strStadium"),
                            "stadium_capacity": team.get("intStadiumCapacity"),
                            "location": team.get("strStadiumLocation"),
                            "country": team.get("strCountry"),
                            "league": team.get("strLeague"),
                            "logo": team.get("strTeamBadge"),
                            "jersey": team.get("strTeamJersey"),
                            "description": team.get("strDescriptionEN"),
                            "website": team.get("strWebsite"),
                            "facebook": team.get("strFacebook"),
                            "twitter": team.get("strTwitter"),
                            "instagram": team.get("strInstagram"),
                            "formed_year": team.get("intFormedYear")
                        }

                        self._cache[cache_key] = result
                        self._cache_time[cache_key] = datetime.now()
                        return result

        except Exception as e:
            logger.error(f"Ошибка получения деталей команды {team_name}: {e}")

        return {}

    async def get_last_matches_thesportsdb(self, team_name: str, limit: int = 5) -> List[Dict]:
        """Получить последние матчи команды из TheSportsDB"""
        cache_key = f"last_matches_tsdb_{team_name}_{limit}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            # Сначала найдём ID команды
            team_details = await self.get_team_details_thesportsdb(team_name)
            if not team_details:
                return []

            # Используем поиск по названию лиги
            url = f"{self.apis['thesportsdb']['base_url']}/eventslast.php"
            params = {"id": team_details.get("idTeam", "")}  # Нужен ID команды

            # Альтернативный метод - поиск по названию
            url = f"{self.apis['thesportsdb']['base_url']}/searchevents.php"
            params = {"e": f"{team_name}_"}  # Частичный поиск

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    events = data.get("event", [])[:limit]

                    matches = []
                    for event in events:
                        match_data = {
                            "date": event.get("dateEvent"),
                            "time": event.get("strTime"),
                            "home_team": event.get("strHomeTeam"),
                            "away_team": event.get("strAwayTeam"),
                            "home_score": event.get("intHomeScore"),
                            "away_score": event.get("intAwayScore"),
                            "league": event.get("strLeague"),
                            "round": event.get("intRound"),
                            "venue": event.get("strVenue"),
                            "status": event.get("strStatus")
                        }
                        matches.append(match_data)

                    self._cache[cache_key] = matches
                    self._cache_time[cache_key] = datetime.now()
                    return matches

        except Exception as e:
            logger.error(f"Ошибка получения матчей для {team_name}: {e}")

        return []

    async def get_bundesliga_data(self) -> List[Dict]:
        """Получить данные Бундеслиги из OpenLigaDB"""
        cache_key = "bundesliga_matches"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            # Текущие матчи Бундеслиги
            url = f"{self.apis['openligadb']['base_url']}/getmatchdata/bl1"

            async with self.session.get(url) as response:
                if response.status == 200:
                    matches = await response.json()

                    result = []
                    for match in matches:
                        match_data = {
                            "match_id": match.get("matchID"),
                            "date": match.get("matchDateTime"),
                            "home_team": match.get("team1", {}).get("teamName"),
                            "away_team": match.get("team2", {}).get("teamName"),
                            "home_logo": match.get("team1", {}).get("teamIconUrl"),
                            "away_logo": match.get("team2", {}).get("teamIconUrl"),
                            "home_score": None,
                            "away_score": None,
                            "finished": match.get("matchIsFinished"),
                            "location": match.get("location", {}).get("locationCity")
                        }

                        # Получаем счёт если матч завершён
                        if match.get("matchResults"):
                            for result_item in match.get("matchResults", []):
                                if result_item.get("resultTypeID") == 2:  # Конечный результат
                                    match_data["home_score"] = result_item.get("pointsTeam1")
                                    match_data["away_score"] = result_item.get("pointsTeam2")

                        result.append(match_data)

                    self._cache[cache_key] = result
                    self._cache_time[cache_key] = datetime.now()
                    return result

        except Exception as e:
            logger.error(f"Ошибка получения данных Бундеслиги: {e}")

        return []

    async def get_league_table_openliga(self, league: str = "bl1", season: int = 2024) -> List[Dict]:
        """Получить таблицу лиги из OpenLigaDB"""
        cache_key = f"table_{league}_{season}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            url = f"{self.apis['openligadb']['base_url']}/getbltable/{league}/{season}"

            async with self.session.get(url) as response:
                if response.status == 200:
                    table = await response.json()

                    result = []
                    for team in table:
                        team_data = {
                            "position": team.get("position"),
                            "team_name": team.get("teamName"),
                            "logo": team.get("teamIconUrl"),
                            "points": team.get("points"),
                            "games": team.get("matches"),
                            "won": team.get("won"),
                            "draw": team.get("draw"),
                            "lost": team.get("lost"),
                            "goals": team.get("goals"),
                            "goals_against": team.get("opponentGoals"),
                            "goal_diff": team.get("goalDiff")
                        }
                        result.append(team_data)

                    self._cache[cache_key] = result
                    self._cache_time[cache_key] = datetime.now()
                    return result

        except Exception as e:
            logger.error(f"Ошибка получения таблицы {league}: {e}")

        return []

    async def combine_data_sources(self, home_team: str, away_team: str) -> Dict:
        """Объединить данные из всех источников"""
        tasks = [
            self.get_team_details_thesportsdb(home_team),
            self.get_team_details_thesportsdb(away_team),
            self.get_last_matches_thesportsdb(home_team),
            self.get_last_matches_thesportsdb(away_team),
            self.get_team_logos(home_team),
            self.get_team_logos(away_team)
        ]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        combined = {
            "home_team_details": results[0] if not isinstance(results[0], Exception) else {},
            "away_team_details": results[1] if not isinstance(results[1], Exception) else {},
            "home_recent_matches": results[2] if not isinstance(results[2], Exception) else [],
            "away_recent_matches": results[3] if not isinstance(results[3], Exception) else [],
            "home_logo": results[4] if not isinstance(results[4], Exception) else None,
            "away_logo": results[5] if not isinstance(results[5], Exception) else None,
            "data_quality": self._assess_data_quality(results)
        }

        return combined

    def _assess_data_quality(self, results: List) -> str:
        """Оценить качество полученных данных"""
        valid_results = sum(1 for r in results if not isinstance(r, Exception) and r)

        if valid_results >= 5:
            return "excellent"
        elif valid_results >= 3:
            return "good"
        elif valid_results >= 1:
            return "partial"
        else:
            return "poor"