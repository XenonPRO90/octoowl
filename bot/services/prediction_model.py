"""
Модель предсказания результатов на основе Elo рейтинга
"""

import math
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
import random
import asyncio
import logging

logger = logging.getLogger(__name__)


@dataclass
class Prediction:
    """Предсказание матча"""
    home_win: float
    draw: float
    away_win: float
    predicted_score: Tuple[int, int]
    confidence: float

    @property
    def favorite(self) -> str:
        """Определить фаворита"""
        if self.home_win > self.away_win and self.home_win > self.draw:
            return "home"
        elif self.away_win > self.home_win and self.away_win > self.draw:
            return "away"
        else:
            return "draw"

    def get_verdict(self, home_team: str, away_team: str) -> str:
        """Получить вердикт предсказания"""
        if self.favorite == "home":
            return f"🏆 {home_team} победит"
        elif self.favorite == "away":
            return f"🏆 {away_team} победит"
        else:
            return "🤝 Ничья"


class EloRatingSystem:
    """Система рейтинга Elo для футбольных команд"""

    def __init__(self):
        self.ratings = self._initialize_ratings()
        self.k_factor = 32  # Фактор изменения рейтинга
        self.home_advantage = 100  # Преимущество домашней команды

    def _initialize_ratings(self) -> Dict[str, float]:
        """Инициализация начальных рейтингов команд"""
        # Топ команды с высоким рейтингом
        top_teams = {
            # Англия
            "Manchester City": 2100,
            "Arsenal": 2000,
            "Liverpool": 2050,
            "Manchester United": 1950,
            "Chelsea": 1900,
            "Tottenham": 1850,
            "Newcastle": 1800,

            # Испания
            "Real Madrid": 2150,
            "Barcelona": 2050,
            "Atletico Madrid": 1900,
            "Sevilla": 1800,
            "Real Sociedad": 1750,

            # Германия
            "Bayern Munich": 2100,
            "Borussia Dortmund": 1900,
            "RB Leipzig": 1850,
            "Bayer Leverkusen": 1950,

            # Италия
            "Inter": 1950,
            "Milan": 1900,
            "Napoli": 2000,
            "Juventus": 1850,
            "Roma": 1800,

            # Франция
            "PSG": 2000,
            "Marseille": 1700,
            "Monaco": 1750,
            "Lyon": 1650,

            # Другие
            "Ajax": 1700,
            "Benfica": 1750,
            "Porto": 1800,
            "PSV": 1650,
            "Sporting CP": 1700,
        }

        return top_teams

    def get_rating(self, team: str) -> float:
        """Получить рейтинг команды"""
        # Если команды нет в базе, даем средний рейтинг
        return self.ratings.get(team, 1500)

    def calculate_expected_score(self, rating_a: float, rating_b: float) -> float:
        """Рассчитать ожидаемый результат"""
        return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

    def update_ratings(self, home_team: str, away_team: str,
                       home_score: int, away_score: int):
        """Обновить рейтинги после матча"""
        home_rating = self.get_rating(home_team)
        away_rating = self.get_rating(away_team)

        # Учитываем домашнее преимущество
        home_rating_adj = home_rating + self.home_advantage

        # Рассчитываем ожидаемые результаты
        home_expected = self.calculate_expected_score(home_rating_adj, away_rating)
        away_expected = 1 - home_expected

        # Фактические результаты
        if home_score > away_score:
            home_actual, away_actual = 1, 0
        elif home_score < away_score:
            home_actual, away_actual = 0, 1
        else:
            home_actual, away_actual = 0.5, 0.5

        # Обновляем рейтинги
        self.ratings[home_team] = home_rating + self.k_factor * (home_actual - home_expected)
        self.ratings[away_team] = away_rating + self.k_factor * (away_actual - away_expected)


class PredictionModel:
    """Модель для предсказания матчей"""

    def __init__(self):
        self.elo_system = EloRatingSystem()

    def predict_match(self, home_team: str, away_team: str,
                      competition: Optional[str] = None, match_date: Optional[str] = None) -> Prediction:
        """Предсказать результат матча"""

        # Получаем рейтинги команд
        home_rating = self.elo_system.get_rating(home_team)
        away_rating = self.elo_system.get_rating(away_team)

        # Учитываем домашнее преимущество
        home_rating_adj = home_rating + self.elo_system.home_advantage

        # Рассчитываем базовые вероятности
        home_win_base = self.elo_system.calculate_expected_score(
            home_rating_adj, away_rating
        )

        # Распределяем вероятности (упрощенная модель)
        # В реальности нужна более сложная модель
        draw_factor = 0.25  # Базовая вероятность ничьей

        if abs(home_rating - away_rating) < 100:
            # Близкие по силе команды - больше шанс ничьей
            draw_prob = draw_factor + 0.1
        elif abs(home_rating - away_rating) < 200:
            draw_prob = draw_factor
        else:
            # Большая разница - меньше шанс ничьей
            draw_prob = draw_factor - 0.05

        # Корректируем вероятности
        home_win = home_win_base * (1 - draw_prob)
        away_win = (1 - home_win_base) * (1 - draw_prob)
        draw = draw_prob

        # Нормализуем чтобы сумма была 1
        total = home_win + draw + away_win
        home_win /= total
        away_win /= total
        draw /= total

        # Предсказываем счет (упрощенная модель)
        # Используем детерминированную версию с seed на основе команд
        predicted_score = self._predict_score_deterministic(home_team, away_team, home_win, away_win, draw, match_date)

        # Рассчитываем уверенность
        confidence = self._calculate_confidence(home_win, draw, away_win)

        return Prediction(
            home_win=round(home_win, 3),
            draw=round(draw, 3),
            away_win=round(away_win, 3),
            predicted_score=predicted_score,
            confidence=confidence
        )

    def _predict_score(self, home_win: float, away_win: float,
                       draw: float) -> Tuple[int, int]:
        """Предсказать наиболее вероятный счет (старая версия для совместимости)"""

        # Определяем наиболее вероятный исход
        max_prob = max(home_win, draw, away_win)

        # Генерируем счет в соответствии с наиболее вероятным исходом
        if max_prob == home_win:
            # Домашняя победа
            if home_win > 0.7:
                scores = [(3, 0), (3, 1), (2, 0), (4, 1)]
            elif home_win > 0.5:
                scores = [(2, 0), (2, 1), (3, 1)]
            else:
                scores = [(1, 0), (2, 1)]
        elif max_prob == away_win:
            # Гостевая победа
            if away_win > 0.7:
                scores = [(0, 3), (1, 3), (0, 2), (1, 4)]
            elif away_win > 0.5:
                scores = [(0, 2), (1, 2), (1, 3)]
            else:
                scores = [(0, 1), (1, 2)]
        else:
            # Ничья наиболее вероятна
            if draw > 0.5:
                scores = [(1, 1), (2, 2)]
            else:
                scores = [(0, 0), (1, 1)]

        # Выбираем случайный счет из вероятных
        return random.choice(scores)

    def _predict_score_deterministic(self, home_team: str, away_team: str,
                                    home_win: float, away_win: float,
                                    draw: float, match_date: Optional[str] = None) -> Tuple[int, int]:
        """Предсказать счет детерминированно на основе данных матча"""

        # Создаем уникальный seed на основе команд и даты
        import hashlib
        import datetime

        # Если нет даты, используем сегодняшнюю
        if not match_date:
            match_date = datetime.date.today().isoformat()

        # Создаем строку для хеширования
        seed_string = f"{home_team}_{away_team}_{match_date}"

        # Генерируем hash и используем его как seed
        hash_value = hashlib.md5(seed_string.encode()).hexdigest()
        seed = int(hash_value[:8], 16)  # Используем первые 8 символов hex как seed

        # Создаем локальный Random с этим seed
        local_random = random.Random(seed)

        # Определяем наиболее вероятный исход
        max_prob = max(home_win, draw, away_win)

        # Генерируем счет в соответствии с наиболее вероятным исходом
        if max_prob == home_win:
            # Домашняя победа
            if home_win > 0.7:
                scores = [(3, 0), (3, 1), (2, 0), (4, 1)]
            elif home_win > 0.5:
                scores = [(2, 0), (2, 1), (3, 1)]
            else:
                scores = [(1, 0), (2, 1)]
        elif max_prob == away_win:
            # Гостевая победа
            if away_win > 0.7:
                scores = [(0, 3), (1, 3), (0, 2), (1, 4)]
            elif away_win > 0.5:
                scores = [(0, 2), (1, 2), (1, 3)]
            else:
                scores = [(0, 1), (1, 2)]
        else:
            # Ничья наиболее вероятна
            if draw > 0.5:
                scores = [(1, 1), (2, 2)]
            else:
                scores = [(0, 0), (1, 1)]

        # Выбираем счет детерминированно с использованием локального Random
        return local_random.choice(scores)

    def _calculate_confidence(self, home_win: float, draw: float,
                             away_win: float) -> float:
        """Рассчитать уверенность в прогнозе"""

        # Чем больше разница между вероятностями, тем выше уверенность
        max_prob = max(home_win, draw, away_win)

        if max_prob > 0.6:
            confidence = 0.9
        elif max_prob > 0.5:
            confidence = 0.7
        elif max_prob > 0.4:
            confidence = 0.5
        else:
            confidence = 0.3

        return confidence

    async def get_analysis_factors(self, home_team: str, away_team: str, competition: str = None) -> Dict[str, str]:
        """Получить 8 факторов анализа (фирменная фишка OctoOwl) с реальными данными"""

        from bot.services.real_data_fetcher import RealDataFetcher

        # Базовые рейтинги Elo
        home_rating = self.elo_system.get_rating(home_team)
        away_rating = self.elo_system.get_rating(away_team)
        rating_diff = home_rating - away_rating

        factors = {}

        try:
            async with RealDataFetcher() as fetcher:
                # Получаем реальные данные
                tasks = [
                    fetcher.get_team_form(home_team, competition),
                    fetcher.get_team_form(away_team, competition),
                    fetcher.get_head_to_head(home_team, away_team),
                    fetcher.get_home_away_stats(home_team),
                    fetcher.get_home_away_stats(away_team),
                    fetcher.get_team_standings(home_team, competition),
                    fetcher.get_team_standings(away_team, competition)
                ]

                results = await asyncio.gather(*tasks, return_exceptions=True)

                home_form_data = results[0] if not isinstance(results[0], Exception) else None
                away_form_data = results[1] if not isinstance(results[1], Exception) else None
                h2h_data = results[2] if not isinstance(results[2], Exception) else None
                home_stats = results[3] if not isinstance(results[3], Exception) else None
                away_stats = results[4] if not isinstance(results[4], Exception) else None
                home_standings = results[5] if not isinstance(results[5], Exception) else None
                away_standings = results[6] if not isinstance(results[6], Exception) else None

                # 1. Текущая форма (реальная из последних 5 матчей)
                if home_form_data and away_form_data:
                    home_form_str = home_form_data.get("form_string", "")[:5]
                    away_form_str = away_form_data.get("form_string", "")[:5]
                    home_points = home_form_data.get("points", 0)
                    away_points = away_form_data.get("points", 0)

                    # Определяем кто в лучшей форме
                    if home_points > away_points:
                        advantage = f"➕ Преимущество у {home_team}"
                    elif away_points > home_points:
                        advantage = f"➕ Преимущество у {away_team}"
                    else:
                        advantage = "⚖️ Равная форма"

                    factors["📊 Форма команд"] = f"🏠 {home_team}: {home_form_str} ({home_points} очков)\n      ✈️ {away_team}: {away_form_str} ({away_points} очков)\n      {advantage}"
                else:
                    # Fallback на Elo-based форму
                    home_form = "Отличная" if home_rating > 1800 else "Хорошая" if home_rating > 1600 else "Средняя"
                    away_form = "Отличная" if away_rating > 1800 else "Хорошая" if away_rating > 1600 else "Средняя"

                    if home_rating > away_rating + 100:
                        advantage = f"➕ {home_team} в лучшей форме"
                    elif away_rating > home_rating + 100:
                        advantage = f"➕ {away_team} в лучшей форме"
                    else:
                        advantage = "⚖️ Команды в равной форме"

                    factors["📊 Форма команд"] = f"🏠 {home_team}: {home_form}\n      ✈️ {away_team}: {away_form}\n      {advantage}"

                # 2. История очных встреч (реальная)
                if h2h_data and h2h_data.get("total_matches", 0) > 0:
                    home_wins = h2h_data.get("home_wins", 0)
                    away_wins = h2h_data.get("away_wins", 0)
                    draws = h2h_data.get("draws", 0)
                    total = h2h_data.get("total_matches", 0)

                    stats_text = f"Последние {total} встреч: {home_wins}W-{draws}D-{away_wins}L"

                    if home_wins > away_wins * 1.5:
                        advantage = f"➕ {home_team} доминирует в очных встречах"
                    elif away_wins > home_wins * 1.5:
                        advantage = f"➕ {away_team} имеет психологическое преимущество"
                    else:
                        advantage = "⚖️ История встреч не даёт явного преимущества"

                    factors["⚔️ История встреч"] = f"{stats_text}\n      {advantage}"
                else:
                    # Fallback
                    if rating_diff > 200:
                        factors["⚔️ История встреч"] = f"Первая встреча\n      ➕ {home_team} сильнее по рейтингу"
                    elif rating_diff < -200:
                        factors["⚔️ История встреч"] = f"Первая встреча\n      ➕ {away_team} сильнее по рейтингу"
                    else:
                        factors["⚔️ История встреч"] = "Первая встреча\n      ⚖️ Равные по силе соперники"

                # 3. Статистика дома/в гостях (реальная)
                if home_stats and away_stats:
                    home_home = home_stats.get("home", {})
                    away_away = away_stats.get("away", {})

                    home_win_rate = home_home.get("wins", 0) / max(sum([home_home.get("wins", 0), home_home.get("draws", 0), home_home.get("losses", 0)]), 1)
                    away_win_rate = away_away.get("wins", 0) / max(sum([away_away.get("wins", 0), away_away.get("draws", 0), away_away.get("losses", 0)]), 1)

                    stats_text = f"🏠 Дома: {home_win_rate*100:.0f}% побед | ✈️ В гостях: {away_win_rate*100:.0f}% побед"

                    # Анализ преимущества домашнего поля
                    if home_win_rate > 0.6:
                        advantage = f"➕ {home_team} - крепость дома!"
                    elif away_win_rate > 0.5:
                        advantage = f"➕ {away_team} отлично играет в гостях"
                    else:
                        advantage = "⚖️ Фактор домашнего поля стандартный"

                    factors["🏠 Фактор поля"] = f"{stats_text}\n      {advantage}"
                else:
                    factors["🏠 Фактор поля"] = f"Стандартное преимущество хозяев\n      ➕ {home_team} играет дома (+100 Elo)"

                # 4. Позиция в турнирной таблице
                if home_standings and away_standings:
                    home_pos = home_standings.get("position", "?")
                    away_pos = away_standings.get("position", "?")
                    home_pts = home_standings.get("points", 0)
                    away_pts = away_standings.get("points", 0)

                    table_text = f"🏠 {home_team}: {home_pos} место ({home_pts} очков)\n      ✈️ {away_team}: {away_pos} место ({away_pts} очков)"

                    # Анализ мотивации на основе позиций
                    if isinstance(home_pos, int) and isinstance(away_pos, int):
                        if home_pos <= 4 and away_pos >= 15:
                            advantage = f"➕ {home_team} борется за ЛЧ, {away_team} без мотивации"
                        elif away_pos <= 4 and home_pos >= 15:
                            advantage = f"➕ {away_team} борется за ЛЧ, важные очки"
                        elif home_pos >= 18 or away_pos >= 18:
                            advantage = "⚡ Борьба за выживание - максимальная мотивация!"
                        else:
                            advantage = "⚖️ Обе команды имеют турнирную мотивацию"
                    else:
                        advantage = "⚖️ Турнирная мотивация стандартная"

                    factors["🏆 Турнирное положение"] = f"{table_text}\n      {advantage}"
                else:
                    elo_text = f"🏠 {home_team}: Elo {int(home_rating)}\n      ✈️ {away_team}: Elo {int(away_rating)}"
                    if rating_diff > 150:
                        advantage = f"➕ {home_team} - явный фаворит"
                    elif rating_diff < -150:
                        advantage = f"➕ {away_team} - явный фаворит"
                    else:
                        advantage = "⚖️ Равные по силе команды"
                    factors["🏆 Силы команд"] = f"{elo_text}\n      {advantage}"

                # 5. Голевая статистика (из формы)
                if home_form_data and away_form_data:
                    home_gf = home_form_data.get("goals_for", 0)
                    home_ga = home_form_data.get("goals_against", 0)
                    away_gf = away_form_data.get("goals_for", 0)
                    away_ga = away_form_data.get("goals_against", 0)

                    home_avg_scored = home_gf / max(len(home_form_data.get("matches", [1])), 1)
                    away_avg_scored = away_gf / max(len(away_form_data.get("matches", [1])), 1)
                    home_avg_conceded = home_ga / max(len(home_form_data.get("matches", [1])), 1)
                    away_avg_conceded = away_ga / max(len(away_form_data.get("matches", [1])), 1)

                    attack_text = f"⚽ Атака: {home_avg_scored:.1f} vs {away_avg_scored:.1f} голов/матч\n      🛡️ Защита: {home_avg_conceded:.1f} vs {away_avg_conceded:.1f} пропускают"

                    # Анализ стиля игры
                    total_expected = home_avg_scored + away_avg_scored
                    if total_expected > 3.5:
                        advantage = "🎯 Ожидается открытый футбол с голами"
                    elif total_expected < 2:
                        advantage = "🔒 Вероятна оборонительная игра"
                    else:
                        advantage = "⚖️ Стандартная результативность"

                    factors["⚽ Атака vs Защита"] = f"{attack_text}\n      {advantage}"
                else:
                    factors["⚽ Атака vs Защита"] = "Стандартная результативность ожидается\n      ⚖️ 2-3 гола в матче"

                # 6. Серии и тренды
                if home_form_data and away_form_data:
                    home_form_str = home_form_data.get("form_string", "")
                    away_form_str = away_form_data.get("form_string", "")

                    # Считаем текущие серии
                    home_streak = self._calculate_streak(home_form_str)
                    away_streak = self._calculate_streak(away_form_str)

                    streaks_text = f"🏠 {home_team}: {home_streak}\n      ✈️ {away_team}: {away_streak}"

                    # Анализ momentum
                    if "побед подряд" in home_streak and "поражений" in away_streak:
                        advantage = f"➕ {home_team} на волне, {away_team} в кризисе"
                    elif "побед подряд" in away_streak and "поражений" in home_streak:
                        advantage = f"➕ {away_team} в отличном ходу"
                    elif "побед" in home_streak and "побед" in away_streak:
                        advantage = "⚡ Встреча двух команд в форме!"
                    else:
                        advantage = "⚖️ Обе команды ищут стабильность"

                    factors["📈 Текущие серии"] = f"{streaks_text}\n      {advantage}"
                else:
                    trend = "Стабильные показатели" if abs(rating_diff) < 100 else f"Перевес {'хозяев' if rating_diff > 0 else 'гостей'}"
                    factors["📈 Текущие серии"] = f"Нет данных о сериях\n      ⚖️ {trend}"

                # 7. Контекст матча (важность для каждой команды)
                context_factors = []

                if home_standings and away_standings:
                    home_pos = home_standings.get("position", 20)
                    away_pos = away_standings.get("position", 20)

                    if isinstance(home_pos, int):
                        if home_pos <= 4:
                            context_factors.append(f"{home_team} борется за ЛЧ")
                        elif home_pos >= 18:
                            context_factors.append(f"{home_team} борется за выживание")

                    if isinstance(away_pos, int):
                        if away_pos <= 4:
                            context_factors.append(f"{away_team} борется за ЛЧ")
                        elif away_pos >= 18:
                            context_factors.append(f"{away_team} борется за выживание")

                # Дерби или принципиальный матч
                derby_teams = {
                    ("Real Madrid", "Barcelona"), ("Barcelona", "Real Madrid"),
                    ("Manchester United", "Manchester City"), ("Manchester City", "Manchester United"),
                    ("Liverpool", "Everton"), ("Everton", "Liverpool"),
                    ("Milan", "Inter"), ("Inter", "Milan"),
                    ("Roma", "Lazio"), ("Lazio", "Roma")
                }

                if (home_team, away_team) in derby_teams:
                    context_factors.append("⚡ ДЕРБИ! Форма не важна")

                if context_factors:
                    factors["🎯 Контекст матча"] = " | ".join(context_factors[:2]) + f"\n      ⚡ Матч особой важности"
                else:
                    factors["🎯 Контекст матча"] = "Рядовой матч чемпионата\n      ⚖️ Стандартная мотивация обеих команд"

                # 8. X-фактор (неочевидные факторы матча)
                x_factors = []

                # Анализируем различные факторы
                if home_form_data and away_form_data:
                    home_wins = home_form_data.get("wins", 0)
                    away_wins = away_form_data.get("wins", 0)

                    if home_wins > 3 and away_wins < 2:
                        x_factors.append(("➕ Психологическое давление на гостей", home_team))
                    elif away_wins > 3 and home_wins < 2:
                        x_factors.append(("➕ Гости без страха едут за победой", away_team))

                if h2h_data:
                    home_h2h = h2h_data.get("home_wins", 0)
                    away_h2h = h2h_data.get("away_wins", 0)
                    if home_h2h > away_h2h * 2:
                        x_factors.append(("➕ Историческое преимущество хозяев", home_team))

                # Время года и погода
                import datetime
                month = datetime.datetime.now().month
                if month in [12, 1, 2]:
                    x_factors.append(("❄️ Зимние условия - важна физика", None))
                elif month in [7, 8]:
                    x_factors.append(("☀️ Жара может повлиять на темп", None))

                # Если нет особых факторов
                if not x_factors:
                    x_factors = [
                        ("⚡ Поддержка трибун может стать решающей", home_team),
                        ("🎯 Первый гол критически важен", None),
                        ("🔮 Матч может решить один момент", None)
                    ]

                # Делаем выбор X-фактора детерминированным
                import hashlib
                factor_seed = f"{home_team}_{away_team}_xfactor"
                factor_hash = int(hashlib.md5(factor_seed.encode()).hexdigest()[:8], 16)
                chosen_factor = x_factors[factor_hash % len(x_factors)]
                factor_text = chosen_factor[0]

                if chosen_factor[1]:
                    advantage_text = f"\n      {factor_text}"
                else:
                    advantage_text = f"\n      {factor_text}"

                factors["🎰 X-фактор"] = f"Неочевидное преимущество{advantage_text}"

        except Exception as e:
            logger.error(f"Ошибка получения реальных данных: {e}")
            # Fallback на старую систему
            return self._get_fallback_factors(home_team, away_team, home_rating, away_rating, rating_diff)

        return factors

    def _calculate_streak(self, form_string: str) -> str:
        """Вычислить текущую серию"""
        if not form_string:
            return "Нет данных"

        last_result = form_string[0]
        streak_count = 1

        for result in form_string[1:]:
            if result == last_result:
                streak_count += 1
            else:
                break

        if last_result == 'W':
            return f"{streak_count} побед подряд 🔥"
        elif last_result == 'D':
            return f"{streak_count} ничьих подряд"
        elif last_result == 'L':
            return f"{streak_count} поражений подряд 📉"

        return "Нестабильная форма"

    def _get_fallback_factors(self, home_team: str, away_team: str,
                              home_rating: float, away_rating: float,
                              rating_diff: float) -> Dict[str, str]:
        """Fallback факторы на основе Elo"""
        home_form = "Отличная" if home_rating > 1800 else "Хорошая" if home_rating > 1600 else "Средняя"
        away_form = "Отличная" if away_rating > 1800 else "Хорошая" if away_rating > 1600 else "Средняя"

        if rating_diff > 200:
            history = f"{home_team} доминирует в очных встречах"
        elif rating_diff < -200:
            history = f"{away_team} имеет превосходство в истории"
        else:
            history = "Равные соперники, интрига в каждом матче"

        if home_rating > 1900 or away_rating > 1900:
            motivation = "Борьба за еврокубки и титулы"
        elif home_rating < 1400 or away_rating < 1400:
            motivation = "Борьба за выживание в лиге"
        else:
            motivation = "Стремление подняться в таблице"

        trend = "Стабильные показатели" if abs(rating_diff) < 100 else f"Перевес в сторону {'хозяев' if rating_diff > 0 else 'гостей'}"

        x_factors = [
            "Поддержка трибун может стать решающей",
            "Погодные условия могут повлиять на игру",
            "Судейские решения могут быть критическими",
            "Психологическое давление на фаворита",
            "Возможна недооценка соперника"
        ]

        return {
            "🏆 Рейтинг Elo": f"{home_team}: {int(home_rating)} | {away_team}: {int(away_rating)}",
            "🏠 Домашний фактор": f"Хозяева получают +100 Elo (сейчас: {int(home_rating + 100)})",
            "📊 Форма команд": f"{home_team}: {home_form} | {away_team}: {away_form}",
            "⚔️ Личные встречи": history,
            "🤕 Состав команд": "Основные игроки в строю",
            "🎯 Мотивация": motivation,
            "🌡️ Текущий момент": trend,
            "🎰 X-фактор": x_factors[0]  # Детерминированный выбор
        }

    # Синхронная обертка для обратной совместимости
    def get_analysis_factors_sync(self, home_team: str, away_team: str) -> Dict[str, str]:
        """Синхронная версия для обратной совместимости"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.get_analysis_factors(home_team, away_team))
        finally:
            loop.close()