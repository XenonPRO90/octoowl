"""
Модели базы данных для OctoOwl
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    ForeignKey, Text, JSON, Index, UniqueConstraint
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    language = Column(String(10), default="ru")
    humor_level = Column(String(20), default="light")

    # Геймификация
    points = Column(Integer, default=0)
    level = Column(Integer, default=0)
    current_streak = Column(Integer, default=0)
    best_streak = Column(Integer, default=0)

    # Реферальная система
    referral_code = Column(String(20), unique=True)
    referred_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Даты
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    last_daily_bonus = Column(DateTime, nullable=True)

    # Связи
    predictions = relationship("Prediction", back_populates="user")
    achievements = relationship("UserAchievement", back_populates="user")
    quiz_answers = relationship("QuizAnswer", back_populates="user")
    referrals = relationship("User", backref="referrer", remote_side=[id])

    def __repr__(self):
        return f"<User(id={self.id}, telegram_id={self.telegram_id}, username={self.username})>"


class Team(Base):
    """Модель команды"""
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    country = Column(String(50), nullable=True)
    league = Column(String(100), nullable=True)
    elo_rating = Column(Float, default=1500)

    # Статистика
    matches_played = Column(Integer, default=0)
    wins = Column(Integer, default=0)
    draws = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    goals_scored = Column(Integer, default=0)
    goals_conceded = Column(Integer, default=0)

    # API идентификаторы
    api_football_id = Column(Integer, nullable=True, unique=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Связи
    home_matches = relationship("Match", back_populates="home_team", foreign_keys="Match.home_team_id")
    away_matches = relationship("Match", back_populates="away_team", foreign_keys="Match.away_team_id")


class Match(Base):
    """Модель матча"""
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True)
    home_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    away_team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)

    competition = Column(String(100), nullable=False)
    season = Column(String(20), nullable=True)
    round = Column(String(50), nullable=True)

    kickoff_time = Column(DateTime, nullable=False, index=True)
    status = Column(String(20), default="SCHEDULED")  # SCHEDULED, LIVE, FINISHED, POSTPONED

    # Результат
    home_score = Column(Integer, nullable=True)
    away_score = Column(Integer, nullable=True)

    # Вероятности (от модели)
    home_win_prob = Column(Float, nullable=True)
    draw_prob = Column(Float, nullable=True)
    away_win_prob = Column(Float, nullable=True)
    predicted_score = Column(JSON, nullable=True)  # {"home": 2, "away": 1}

    # API идентификаторы
    api_football_id = Column(Integer, nullable=True, unique=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Связи
    home_team = relationship("Team", back_populates="home_matches", foreign_keys=[home_team_id])
    away_team = relationship("Team", back_populates="away_matches", foreign_keys=[away_team_id])
    predictions = relationship("Prediction", back_populates="match")

    # Индексы
    __table_args__ = (
        Index("idx_kickoff_time", kickoff_time),
        Index("idx_status", status),
    )


class Prediction(Base):
    """Модель прогноза пользователя"""
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    match_id = Column(Integer, ForeignKey("matches.id"), nullable=False)

    # Прогноз пользователя
    predicted_outcome = Column(String(10))  # HOME, DRAW, AWAY
    predicted_score_home = Column(Integer, nullable=True)
    predicted_score_away = Column(Integer, nullable=True)
    confidence = Column(Float, nullable=True)

    # Результат
    is_correct = Column(Boolean, nullable=True)
    is_exact_score = Column(Boolean, nullable=True)
    points_earned = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Связи
    user = relationship("User", back_populates="predictions")
    match = relationship("Match", back_populates="predictions")

    # Уникальность: один пользователь - один прогноз на матч
    __table_args__ = (
        UniqueConstraint("user_id", "match_id"),
        Index("idx_user_match", user_id, match_id),
    )


class Achievement(Base):
    """Модель достижения"""
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(10), nullable=True)
    points = Column(Integer, default=0)
    rarity = Column(String(20), default="common")  # common, rare, epic, legendary

    # Условия получения
    condition_type = Column(String(50))  # predictions_count, streak, accuracy, etc
    condition_value = Column(Integer)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Связи
    user_achievements = relationship("UserAchievement", back_populates="achievement")


class UserAchievement(Base):
    """Связь пользователь-достижение"""
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    achievement_id = Column(Integer, ForeignKey("achievements.id"), nullable=False)

    unlocked_at = Column(DateTime, default=datetime.utcnow)

    # Связи
    user = relationship("User", back_populates="achievements")
    achievement = relationship("Achievement", back_populates="user_achievements")

    # Уникальность
    __table_args__ = (
        UniqueConstraint("user_id", "achievement_id"),
    )


class DailyChallenge(Base):
    """Модель ежедневного челленджа"""
    __tablename__ = "daily_challenges"

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, nullable=False, unique=True)
    challenge_type = Column(String(50))  # match_of_day, quiz, predict_3, etc

    # Данные челленджа
    data = Column(JSON)  # Специфичные данные для типа челленджа

    # Награды
    points_reward = Column(Integer, default=10)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Связи
    participations = relationship("UserDailyChallenge", back_populates="challenge")


class UserDailyChallenge(Base):
    """Участие пользователя в ежедневном челлендже"""
    __tablename__ = "user_daily_challenges"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    challenge_id = Column(Integer, ForeignKey("daily_challenges.id"), nullable=False)

    completed = Column(Boolean, default=False)
    points_earned = Column(Integer, default=0)
    completed_at = Column(DateTime, nullable=True)

    # Связи
    challenge = relationship("DailyChallenge", back_populates="participations")

    # Уникальность
    __table_args__ = (
        UniqueConstraint("user_id", "challenge_id"),
    )


class Quiz(Base):
    """Модель викторины"""
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=False)  # ["option1", "option2", "option3", "option4"]
    correct_answer = Column(Integer, nullable=False)  # Индекс правильного ответа

    category = Column(String(50))  # history, rules, players, teams, etc
    difficulty = Column(String(20), default="medium")  # easy, medium, hard
    points = Column(Integer, default=5)

    # Языки
    language = Column(String(10), default="ru")

    created_at = Column(DateTime, default=datetime.utcnow)

    # Связи
    answers = relationship("QuizAnswer", back_populates="quiz")


class QuizAnswer(Base):
    """Ответ пользователя на викторину"""
    __tablename__ = "quiz_answers"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)

    answer = Column(Integer, nullable=False)
    is_correct = Column(Boolean, nullable=False)
    points_earned = Column(Integer, default=0)

    answered_at = Column(DateTime, default=datetime.utcnow)

    # Связи
    user = relationship("User", back_populates="quiz_answers")
    quiz = relationship("Quiz", back_populates="answers")

    # Уникальность
    __table_args__ = (
        UniqueConstraint("user_id", "quiz_id"),
    )


class Leaderboard(Base):
    """Таблица лидеров (кэш)"""
    __tablename__ = "leaderboard"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    period_type = Column(String(20))  # daily, weekly, monthly, all_time
    period_date = Column(DateTime, nullable=False)

    position = Column(Integer, nullable=False)
    points = Column(Integer, nullable=False)
    predictions_correct = Column(Integer, default=0)
    predictions_total = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Индексы
    __table_args__ = (
        Index("idx_period", period_type, period_date),
        Index("idx_position", position),
        UniqueConstraint("user_id", "period_type", "period_date"),
    )