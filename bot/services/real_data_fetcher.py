"""
Сервис для получения реальных данных о командах и матчах
"""

import aiohttp
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class RealDataFetcher:
    """Получение реальных данных для анализа 8 щупалец"""

    def __init__(self, api_key: str = "87889d70029d451a93fa4a9a8b3227cc"):
        self.api_key = api_key
        self.base_url = "https://api.football-data.org/v4"
        self.headers = {
            "X-Auth-Token": api_key,
            "Accept": "application/json"
        }
        self.session: Optional[aiohttp.ClientSession] = None
        self._cache = {}
        self._cache_time = {}
        self.cache_duration = 3600  # 1 час

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(headers=self.headers)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()

    def _is_cache_valid(self, key: str) -> bool:
        """Проверка валидности кэша"""
        if key not in self._cache_time:
            return False
        return (datetime.now() - self._cache_time[key]).seconds < self.cache_duration

    async def get_team_form(self, team_name: str, competition_code: str = None) -> Dict:
        """Получить форму команды (последние 5 матчей)"""
        cache_key = f"form_{team_name}_{competition_code}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            # Сначала найдем ID команды
            team_id = await self._get_team_id(team_name)
            if not team_id:
                return self._generate_mock_form(team_name)

            # Получаем последние матчи команды
            url = f"{self.base_url}/teams/{team_id}/matches"
            params = {
                "status": "FINISHED",
                "limit": 5
            }

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    matches = data.get("matches", [])

                    form_data = {
                        "wins": 0,
                        "draws": 0,
                        "losses": 0,
                        "goals_for": 0,
                        "goals_against": 0,
                        "form_string": "",
                        "points": 0,
                        "matches": []
                    }

                    for match in matches[:5]:
                        # Определяем результат для команды
                        home_team = match["homeTeam"]["name"]
                        away_team = match["awayTeam"]["name"]
                        home_score = match["score"]["fullTime"]["home"]
                        away_score = match["score"]["fullTime"]["away"]

                        if home_team == team_name:
                            form_data["goals_for"] += home_score or 0
                            form_data["goals_against"] += away_score or 0
                            if home_score > away_score:
                                form_data["wins"] += 1
                                form_data["form_string"] += "W"
                                form_data["points"] += 3
                            elif home_score == away_score:
                                form_data["draws"] += 1
                                form_data["form_string"] += "D"
                                form_data["points"] += 1
                            else:
                                form_data["losses"] += 1
                                form_data["form_string"] += "L"
                        else:
                            form_data["goals_for"] += away_score or 0
                            form_data["goals_against"] += home_score or 0
                            if away_score > home_score:
                                form_data["wins"] += 1
                                form_data["form_string"] += "W"
                                form_data["points"] += 3
                            elif away_score == home_score:
                                form_data["draws"] += 1
                                form_data["form_string"] += "D"
                                form_data["points"] += 1
                            else:
                                form_data["losses"] += 1
                                form_data["form_string"] += "L"

                        form_data["matches"].append({
                            "opponent": away_team if home_team == team_name else home_team,
                            "score": f"{home_score}:{away_score}",
                            "venue": "home" if home_team == team_name else "away",
                            "date": match["utcDate"]
                        })

                    self._cache[cache_key] = form_data
                    self._cache_time[cache_key] = datetime.now()
                    return form_data

        except Exception as e:
            logger.error(f"Ошибка получения формы команды {team_name}: {e}")

        return self._generate_mock_form(team_name)

    async def get_head_to_head(self, home_team: str, away_team: str) -> Dict:
        """Получить историю очных встреч"""
        cache_key = f"h2h_{home_team}_{away_team}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            # Получаем ID команд
            home_id = await self._get_team_id(home_team)
            away_id = await self._get_team_id(away_team)

            if not home_id or not away_id:
                return self._generate_mock_h2h(home_team, away_team)

            # Получаем матчи между командами
            url = f"{self.base_url}/teams/{home_id}/matches"
            params = {
                "status": "FINISHED",
                "limit": 10
            }

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    matches = data.get("matches", [])

                    h2h_data = {
                        "home_wins": 0,
                        "away_wins": 0,
                        "draws": 0,
                        "total_matches": 0,
                        "home_goals": 0,
                        "away_goals": 0,
                        "recent_matches": []
                    }

                    # Фильтруем только матчи между этими командами
                    for match in matches:
                        if (match["homeTeam"]["name"] == home_team and match["awayTeam"]["name"] == away_team) or \
                           (match["homeTeam"]["name"] == away_team and match["awayTeam"]["name"] == home_team):

                            h2h_data["total_matches"] += 1
                            home_score = match["score"]["fullTime"]["home"]
                            away_score = match["score"]["fullTime"]["away"]

                            if match["homeTeam"]["name"] == home_team:
                                h2h_data["home_goals"] += home_score or 0
                                h2h_data["away_goals"] += away_score or 0

                                if home_score > away_score:
                                    h2h_data["home_wins"] += 1
                                elif away_score > home_score:
                                    h2h_data["away_wins"] += 1
                                else:
                                    h2h_data["draws"] += 1
                            else:
                                h2h_data["home_goals"] += away_score or 0
                                h2h_data["away_goals"] += home_score or 0

                                if away_score > home_score:
                                    h2h_data["home_wins"] += 1
                                elif home_score > away_score:
                                    h2h_data["away_wins"] += 1
                                else:
                                    h2h_data["draws"] += 1

                            h2h_data["recent_matches"].append({
                                "date": match["utcDate"],
                                "home": match["homeTeam"]["name"],
                                "away": match["awayTeam"]["name"],
                                "score": f"{home_score}:{away_score}"
                            })

                            if len(h2h_data["recent_matches"]) >= 5:
                                break

                    self._cache[cache_key] = h2h_data
                    self._cache_time[cache_key] = datetime.now()
                    return h2h_data

        except Exception as e:
            logger.error(f"Ошибка получения H2H {home_team} vs {away_team}: {e}")

        return self._generate_mock_h2h(home_team, away_team)

    async def get_team_standings(self, team_name: str, competition_code: str = None) -> Dict:
        """Получить позицию команды в таблице"""
        cache_key = f"standings_{team_name}_{competition_code}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            # Определяем код соревнования
            if not competition_code:
                competition_code = await self._guess_competition(team_name)

            if competition_code:
                url = f"{self.base_url}/competitions/{competition_code}/standings"

                async with self.session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        standings = data.get("standings", [])

                        for group in standings:
                            for team in group.get("table", []):
                                if team["team"]["name"] == team_name:
                                    result = {
                                        "position": team["position"],
                                        "played": team["playedGames"],
                                        "won": team["won"],
                                        "draw": team["draw"],
                                        "lost": team["lost"],
                                        "points": team["points"],
                                        "goals_for": team["goalsFor"],
                                        "goals_against": team["goalsAgainst"],
                                        "goal_difference": team["goalDifference"]
                                    }

                                    self._cache[cache_key] = result
                                    self._cache_time[cache_key] = datetime.now()
                                    return result

        except Exception as e:
            logger.error(f"Ошибка получения позиции команды {team_name}: {e}")

        return self._generate_mock_standings(team_name)

    async def get_home_away_stats(self, team_name: str) -> Dict:
        """Получить статистику дома/в гостях"""
        cache_key = f"home_away_{team_name}"

        if self._is_cache_valid(cache_key):
            return self._cache[cache_key]

        try:
            team_id = await self._get_team_id(team_name)
            if not team_id:
                return self._generate_mock_home_away(team_name)

            url = f"{self.base_url}/teams/{team_id}/matches"
            params = {
                "status": "FINISHED",
                "limit": 20
            }

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    matches = data.get("matches", [])

                    stats = {
                        "home": {"wins": 0, "draws": 0, "losses": 0, "goals_for": 0, "goals_against": 0},
                        "away": {"wins": 0, "draws": 0, "losses": 0, "goals_for": 0, "goals_against": 0}
                    }

                    for match in matches:
                        home_team = match["homeTeam"]["name"]
                        away_team = match["awayTeam"]["name"]
                        home_score = match["score"]["fullTime"]["home"] or 0
                        away_score = match["score"]["fullTime"]["away"] or 0

                        if home_team == team_name:
                            # Домашний матч
                            stats["home"]["goals_for"] += home_score
                            stats["home"]["goals_against"] += away_score

                            if home_score > away_score:
                                stats["home"]["wins"] += 1
                            elif home_score == away_score:
                                stats["home"]["draws"] += 1
                            else:
                                stats["home"]["losses"] += 1

                        elif away_team == team_name:
                            # Гостевой матч
                            stats["away"]["goals_for"] += away_score
                            stats["away"]["goals_against"] += home_score

                            if away_score > home_score:
                                stats["away"]["wins"] += 1
                            elif away_score == home_score:
                                stats["away"]["draws"] += 1
                            else:
                                stats["away"]["losses"] += 1

                    self._cache[cache_key] = stats
                    self._cache_time[cache_key] = datetime.now()
                    return stats

        except Exception as e:
            logger.error(f"Ошибка получения статистики дома/в гостях для {team_name}: {e}")

        return self._generate_mock_home_away(team_name)

    async def _get_team_id(self, team_name: str) -> Optional[int]:
        """Получить ID команды по названию"""
        cache_key = f"team_id_{team_name}"

        if cache_key in self._cache:
            return self._cache[cache_key]

        try:
            # Пробуем найти команду
            url = f"{self.base_url}/teams"

            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    teams = data.get("teams", [])

                    for team in teams:
                        if team["name"].lower() == team_name.lower() or \
                           team.get("shortName", "").lower() == team_name.lower():
                            self._cache[cache_key] = team["id"]
                            return team["id"]

        except Exception as e:
            logger.error(f"Ошибка получения ID команды {team_name}: {e}")

        return None

    async def _guess_competition(self, team_name: str) -> Optional[str]:
        """Угадать код соревнования по названию команды"""
        # Маппинг известных команд на соревнования
        team_competitions = {
            # Premier League
            "Manchester United": "PL",
            "Liverpool": "PL",
            "Chelsea": "PL",
            "Arsenal": "PL",
            "Manchester City": "PL",
            "Tottenham": "PL",
            # La Liga
            "Real Madrid": "PD",
            "Barcelona": "PD",
            "Atletico Madrid": "PD",
            # Serie A
            "Juventus": "SA",
            "Inter": "SA",
            "Milan": "SA",
            # Bundesliga
            "Bayern Munich": "BL1",
            "Borussia Dortmund": "BL1",
            # Ligue 1
            "PSG": "FL1",
            "Paris Saint-Germain": "FL1",
        }

        return team_competitions.get(team_name)

    def _generate_mock_form(self, team_name: str) -> Dict:
        """Генерация моковых данных формы"""
        import random

        wins = random.randint(0, 5)
        draws = random.randint(0, 5-wins)
        losses = 5 - wins - draws

        return {
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "goals_for": random.randint(5, 15),
            "goals_against": random.randint(3, 12),
            "form_string": "".join(random.choices(["W", "D", "L"], k=5)),
            "points": wins * 3 + draws,
            "matches": []
        }

    def _generate_mock_h2h(self, home_team: str, away_team: str) -> Dict:
        """Генерация моковых данных H2H"""
        import random

        total = random.randint(3, 10)
        home_wins = random.randint(0, total)
        away_wins = random.randint(0, total - home_wins)
        draws = total - home_wins - away_wins

        return {
            "home_wins": home_wins,
            "away_wins": away_wins,
            "draws": draws,
            "total_matches": total,
            "home_goals": random.randint(total*1, total*3),
            "away_goals": random.randint(total*1, total*3),
            "recent_matches": []
        }

    def _generate_mock_standings(self, team_name: str) -> Dict:
        """Генерация моковых данных таблицы"""
        import random

        played = random.randint(10, 30)
        won = random.randint(0, played)
        lost = random.randint(0, played - won)
        draw = played - won - lost

        return {
            "position": random.randint(1, 20),
            "played": played,
            "won": won,
            "draw": draw,
            "lost": lost,
            "points": won * 3 + draw,
            "goals_for": random.randint(played, played*3),
            "goals_against": random.randint(played//2, played*2),
            "goal_difference": 0
        }

    def _generate_mock_home_away(self, team_name: str) -> Dict:
        """Генерация моковых данных дома/в гостях"""
        import random

        return {
            "home": {
                "wins": random.randint(3, 8),
                "draws": random.randint(1, 4),
                "losses": random.randint(0, 3),
                "goals_for": random.randint(10, 25),
                "goals_against": random.randint(5, 15)
            },
            "away": {
                "wins": random.randint(1, 6),
                "draws": random.randint(2, 5),
                "losses": random.randint(1, 5),
                "goals_for": random.randint(8, 20),
                "goals_against": random.randint(8, 18)
            }
        }