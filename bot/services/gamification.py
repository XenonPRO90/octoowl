"""
Система геймификации: очки, достижения, рейтинги
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import random


class AchievementType(Enum):
    """Типы достижений"""
    FIRST_PREDICTION = "first_prediction"
    STREAK_3 = "streak_3"
    STREAK_7 = "streak_7"
    STREAK_30 = "streak_30"
    PERFECT_SCORE = "perfect_score"
    ORACLE = "oracle"
    LUCKY_GUESS = "lucky_guess"
    UNDERDOG_WIN = "underdog_win"
    LEAGUE_EXPERT = "league_expert"
    EARLY_BIRD = "early_bird"
    NIGHT_OWL = "night_owl"
    SOCIAL_BUTTERFLY = "social_butterfly"
    GURU = "guru"
    LEGEND = "legend"


@dataclass
class Achievement:
    """Модель достижения"""
    id: str
    name: str
    description: str
    icon: str
    points: int
    rarity: str  # common, rare, epic, legendary

    def format(self) -> str:
        """Форматированный вывод достижения"""
        rarity_stars = {
            "common": "⭐",
            "rare": "⭐⭐",
            "epic": "⭐⭐⭐",
            "legendary": "⭐⭐⭐⭐"
        }
        return f"{self.icon} <b>{self.name}</b> {rarity_stars.get(self.rarity, '')}\n<i>{self.description}</i>\n+{self.points} очков"


# Словарь всех достижений
ACHIEVEMENTS = {
    AchievementType.FIRST_PREDICTION: Achievement(
        id="first_prediction",
        name="Первый шаг",
        description="Сделай свой первый прогноз",
        icon="🎯",
        points=10,
        rarity="common"
    ),
    AchievementType.STREAK_3: Achievement(
        id="streak_3",
        name="В ударе",
        description="3 правильных прогноза подряд",
        icon="🔥",
        points=30,
        rarity="common"
    ),
    AchievementType.STREAK_7: Achievement(
        id="streak_7",
        name="Неделя удачи",
        description="7 правильных прогнозов подряд",
        icon="💥",
        points=100,
        rarity="rare"
    ),
    AchievementType.STREAK_30: Achievement(
        id="streak_30",
        name="Месяц без промахов",
        description="30 правильных прогнозов подряд",
        icon="🌟",
        points=500,
        rarity="legendary"
    ),
    AchievementType.PERFECT_SCORE: Achievement(
        id="perfect_score",
        name="Точный выстрел",
        description="Угадай точный счет матча",
        icon="🎯",
        points=50,
        rarity="rare"
    ),
    AchievementType.ORACLE: Achievement(
        id="oracle",
        name="Оракул",
        description="Точность прогнозов выше 80%",
        icon="🔮",
        points=200,
        rarity="epic"
    ),
    AchievementType.LUCKY_GUESS: Achievement(
        id="lucky_guess",
        name="Везунчик",
        description="Угадай исход с вероятностью менее 20%",
        icon="🍀",
        points=75,
        rarity="rare"
    ),
    AchievementType.UNDERDOG_WIN: Achievement(
        id="underdog_win",
        name="Верю в аутсайдера",
        description="Правильно предскажи победу аутсайдера",
        icon="🦸",
        points=100,
        rarity="rare"
    ),
    AchievementType.LEAGUE_EXPERT: Achievement(
        id="league_expert",
        name="Эксперт лиги",
        description="10 правильных прогнозов в одной лиге",
        icon="🏆",
        points=150,
        rarity="epic"
    ),
    AchievementType.EARLY_BIRD: Achievement(
        id="early_bird",
        name="Ранняя пташка",
        description="Сделай прогноз до 9:00",
        icon="🌅",
        points=20,
        rarity="common"
    ),
    AchievementType.NIGHT_OWL: Achievement(
        id="night_owl",
        name="Ночная сова",
        description="Сделай прогноз после 23:00",
        icon="🦉",
        points=20,
        rarity="common"
    ),
    AchievementType.SOCIAL_BUTTERFLY: Achievement(
        id="social_butterfly",
        name="Душа компании",
        description="Пригласи 5 друзей",
        icon="👥",
        points=100,
        rarity="rare"
    ),
    AchievementType.GURU: Achievement(
        id="guru",
        name="Гуру",
        description="Набери 1000 очков",
        icon="🧙‍♂️",
        points=300,
        rarity="epic"
    ),
    AchievementType.LEGEND: Achievement(
        id="legend",
        name="Легенда",
        description="Набери 10000 очков",
        icon="👑",
        points=1000,
        rarity="legendary"
    )
}


class UserLevel:
    """Система уровней пользователя"""

    LEVELS = [
        (0, "🥚 Икринка"),
        (100, "🐙 Малек"),
        (250, "🦑 Кальмарчик"),
        (500, "🐙 Осьминожек"),
        (1000, "🦉 Совенок"),
        (2000, "🎓 Студент"),
        (3500, "🔮 Предсказатель"),
        (5000, "🧙 Мудрец"),
        (7500, "⭐ Мастер"),
        (10000, "👑 Легенда"),
        (15000, "🌟 Гранд-мастер"),
        (25000, "💫 OctoOwl")
    ]

    @classmethod
    def get_level(cls, points: int) -> Tuple[int, str, int]:
        """Получить уровень по количеству очков
        Возвращает: (уровень, название, очков до следующего)
        """
        current_level = 0
        current_name = cls.LEVELS[0][1]
        next_threshold = cls.LEVELS[1][0]

        for i, (threshold, name) in enumerate(cls.LEVELS):
            if points >= threshold:
                current_level = i
                current_name = name
                if i < len(cls.LEVELS) - 1:
                    next_threshold = cls.LEVELS[i + 1][0]
                else:
                    next_threshold = None

        points_to_next = next_threshold - points if next_threshold else 0
        return current_level, current_name, points_to_next


class PointsCalculator:
    """Калькулятор очков за различные действия"""

    @staticmethod
    def for_prediction(is_correct: bool, confidence: float, odds: float) -> int:
        """Рассчитать очки за прогноз"""
        if not is_correct:
            return 0

        base_points = 10

        # Бонус за уверенность
        confidence_bonus = int(confidence * 20)

        # Бонус за сложность (низкие шансы)
        if odds < 0.3:
            difficulty_bonus = 30
        elif odds < 0.5:
            difficulty_bonus = 15
        else:
            difficulty_bonus = 0

        return base_points + confidence_bonus + difficulty_bonus

    @staticmethod
    def for_exact_score(is_correct: bool) -> int:
        """Очки за точный счет"""
        return 50 if is_correct else 0

    @staticmethod
    def for_daily_login() -> int:
        """Очки за ежедневный вход"""
        return 5

    @staticmethod
    def for_streak(days: int) -> int:
        """Очки за серию дней"""
        if days >= 30:
            return 100
        elif days >= 7:
            return 30
        elif days >= 3:
            return 10
        return 0

    @staticmethod
    def for_referral() -> int:
        """Очки за приглашенного друга"""
        return 50

    @staticmethod
    def for_quiz_correct() -> int:
        """Очки за правильный ответ в викторине"""
        return 5


class GamificationManager:
    """Менеджер системы геймификации"""

    def __init__(self):
        # Временное хранилище в памяти (позже заменим на БД)
        self.user_stats: Dict[int, Dict] = {}

    def get_user_stats(self, user_id: int) -> Dict:
        """Получить статистику пользователя"""
        if user_id not in self.user_stats:
            self.user_stats[user_id] = {
                "points": 0,
                "predictions_total": 0,
                "predictions_correct": 0,
                "current_streak": 0,
                "best_streak": 0,
                "achievements": [],
                "last_daily_bonus": None,
                "referrals": 0,
                "quiz_correct": 0,
                "quiz_total": 0
            }
        return self.user_stats[user_id]

    def add_points(self, user_id: int, points: int, reason: str = "") -> int:
        """Добавить очки пользователю"""
        stats = self.get_user_stats(user_id)
        stats["points"] += points

        # Проверяем достижения за очки
        self._check_points_achievements(user_id, stats["points"])

        return stats["points"]

    def record_prediction(self, user_id: int, is_correct: bool,
                         confidence: float, odds: float) -> Tuple[int, List[Achievement]]:
        """Записать результат прогноза"""
        stats = self.get_user_stats(user_id)
        stats["predictions_total"] += 1

        new_achievements = []
        points_earned = 0

        # Первый прогноз?
        if stats["predictions_total"] == 1:
            new_achievements.append(self._unlock_achievement(user_id, AchievementType.FIRST_PREDICTION))

        if is_correct:
            stats["predictions_correct"] += 1
            stats["current_streak"] += 1

            if stats["current_streak"] > stats["best_streak"]:
                stats["best_streak"] = stats["current_streak"]

            # Очки за правильный прогноз
            points = PointsCalculator.for_prediction(is_correct, confidence, odds)
            points_earned = self.add_points(user_id, points, "correct_prediction")

            # Проверяем достижения за серию
            if stats["current_streak"] == 3:
                new_achievements.append(self._unlock_achievement(user_id, AchievementType.STREAK_3))
            elif stats["current_streak"] == 7:
                new_achievements.append(self._unlock_achievement(user_id, AchievementType.STREAK_7))
            elif stats["current_streak"] == 30:
                new_achievements.append(self._unlock_achievement(user_id, AchievementType.STREAK_30))

            # Везунчик (низкие шансы)
            if odds < 0.2:
                new_achievements.append(self._unlock_achievement(user_id, AchievementType.LUCKY_GUESS))
        else:
            stats["current_streak"] = 0

        # Проверяем достижение "Оракул"
        if stats["predictions_total"] >= 20:
            accuracy = stats["predictions_correct"] / stats["predictions_total"]
            if accuracy >= 0.8:
                new_achievements.append(self._unlock_achievement(user_id, AchievementType.ORACLE))

        return points_earned, [a for a in new_achievements if a is not None]

    def claim_daily_bonus(self, user_id: int) -> Tuple[int, bool]:
        """Получить ежедневный бонус"""
        stats = self.get_user_stats(user_id)
        now = datetime.now()

        if stats["last_daily_bonus"]:
            last_bonus = datetime.fromisoformat(stats["last_daily_bonus"])
            if (now - last_bonus).days < 1:
                return 0, False

        points = PointsCalculator.for_daily_login()
        self.add_points(user_id, points, "daily_bonus")
        stats["last_daily_bonus"] = now.isoformat()

        # Проверяем время для достижений
        hour = now.hour
        new_achievements = []
        if hour < 9:
            ach = self._unlock_achievement(user_id, AchievementType.EARLY_BIRD)
            if ach:
                new_achievements.append(ach)
        elif hour >= 23:
            ach = self._unlock_achievement(user_id, AchievementType.NIGHT_OWL)
            if ach:
                new_achievements.append(ach)

        return points, True

    def _unlock_achievement(self, user_id: int, achievement_type: AchievementType) -> Optional[Achievement]:
        """Разблокировать достижение"""
        stats = self.get_user_stats(user_id)

        if achievement_type.value in stats["achievements"]:
            return None

        achievement = ACHIEVEMENTS[achievement_type]
        stats["achievements"].append(achievement_type.value)
        self.add_points(user_id, achievement.points, f"achievement_{achievement.id}")

        return achievement

    def _check_points_achievements(self, user_id: int, total_points: int):
        """Проверить достижения за набранные очки"""
        if total_points >= 1000:
            self._unlock_achievement(user_id, AchievementType.GURU)
        if total_points >= 10000:
            self._unlock_achievement(user_id, AchievementType.LEGEND)

    def get_leaderboard(self, limit: int = 10) -> List[Tuple[int, int, str]]:
        """Получить таблицу лидеров
        Возвращает: [(user_id, points, level_name), ...]
        """
        sorted_users = sorted(
            self.user_stats.items(),
            key=lambda x: x[1]["points"],
            reverse=True
        )[:limit]

        result = []
        for user_id, stats in sorted_users:
            level, level_name, _ = UserLevel.get_level(stats["points"])
            result.append((user_id, stats["points"], level_name))

        return result

    def format_user_profile(self, user_id: int, username: str = None) -> str:
        """Форматировать профиль пользователя"""
        stats = self.get_user_stats(user_id)
        level, level_name, points_to_next = UserLevel.get_level(stats["points"])

        accuracy = 0
        if stats["predictions_total"] > 0:
            accuracy = (stats["predictions_correct"] / stats["predictions_total"]) * 100

        text = f"👤 <b>Профиль {username or 'Пользователя'}</b>\n\n"
        text += f"📊 <b>Уровень:</b> {level_name}\n"
        text += f"💎 <b>Очки:</b> {stats['points']}"

        if points_to_next > 0:
            text += f" (до след. уровня: {points_to_next})\n"
        else:
            text += "\n"

        text += f"\n📈 <b>Статистика:</b>\n"
        text += f"├ Прогнозов: {stats['predictions_total']}\n"
        text += f"├ Правильных: {stats['predictions_correct']}\n"
        text += f"├ Точность: {accuracy:.1f}%\n"
        text += f"├ Текущая серия: {stats['current_streak']}🔥\n"
        text += f"└ Лучшая серия: {stats['best_streak']}🏆\n"

        if stats["achievements"]:
            text += f"\n🏅 <b>Достижений:</b> {len(stats['achievements'])}\n"
            # Показываем последние 3 достижения
            recent = stats["achievements"][-3:]
            for ach_id in recent:
                ach_type = AchievementType(ach_id)
                ach = ACHIEVEMENTS[ach_type]
                text += f"  {ach.icon} {ach.name}\n"

        return text


# Глобальный экземпляр менеджера
gamification_manager = GamificationManager()