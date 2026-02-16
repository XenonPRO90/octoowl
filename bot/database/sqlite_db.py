"""
Упрощенная база данных SQLite (работает без Docker)
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
import os

# Путь к файлу БД
DB_PATH = os.path.join(os.path.dirname(__file__), '../../octoowl.db')


class SimpleSQLiteDB:
    """Простая БД для хранения данных бота"""

    def __init__(self):
        self.db_path = DB_PATH
        self.init_db()

    def get_connection(self):
        """Получить соединение с БД"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Инициализация таблиц"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                language TEXT DEFAULT 'ru',
                humor_level TEXT DEFAULT 'light',
                points INTEGER DEFAULT 0,
                level INTEGER DEFAULT 0,
                current_streak INTEGER DEFAULT 0,
                best_streak INTEGER DEFAULT 0,
                predictions_total INTEGER DEFAULT 0,
                predictions_correct INTEGER DEFAULT 0,
                referral_code TEXT UNIQUE,
                referred_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица прогнозов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                match_id TEXT NOT NULL,
                home_team TEXT NOT NULL,
                away_team TEXT NOT NULL,
                predicted_outcome TEXT,
                predicted_score_home INTEGER,
                predicted_score_away INTEGER,
                confidence REAL,
                is_correct INTEGER,
                points_earned INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, match_id)
            )
        ''')

        # Таблица достижений
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_achievements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                achievement_code TEXT NOT NULL,
                unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, achievement_code)
            )
        ''')

        # Таблица матчей (кэш)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS matches_cache (
                id TEXT PRIMARY KEY,
                home_team TEXT NOT NULL,
                away_team TEXT NOT NULL,
                competition TEXT,
                kickoff_time TIMESTAMP,
                status TEXT,
                home_score INTEGER,
                away_score INTEGER,
                data JSON,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица викторин
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS quiz_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                is_correct INTEGER,
                points_earned INTEGER DEFAULT 0,
                answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                UNIQUE(user_id, question_id)
            )
        ''')

        conn.commit()
        conn.close()

    # === Методы для работы с пользователями ===

    def get_or_create_user(self, telegram_id: int, **kwargs) -> Dict:
        """Получить или создать пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Проверяем существование
        cursor.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,))
        user = cursor.fetchone()

        if user:
            # Обновляем last_active
            cursor.execute(
                'UPDATE users SET last_active = CURRENT_TIMESTAMP WHERE telegram_id = ?',
                (telegram_id,)
            )
            conn.commit()
        else:
            # Создаем нового
            referral_code = f"OWL{telegram_id:05d}"
            cursor.execute('''
                INSERT INTO users (telegram_id, username, first_name, referral_code)
                VALUES (?, ?, ?, ?)
            ''', (
                telegram_id,
                kwargs.get('username'),
                kwargs.get('first_name'),
                referral_code
            ))
            conn.commit()
            cursor.execute('SELECT * FROM users WHERE telegram_id = ?', (telegram_id,))
            user = cursor.fetchone()

        conn.close()
        return dict(user)

    def update_user(self, telegram_id: int, **kwargs) -> bool:
        """Обновить данные пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        fields = []
        values = []
        for key, value in kwargs.items():
            fields.append(f"{key} = ?")
            values.append(value)

        if not fields:
            return False

        values.append(telegram_id)
        query = f"UPDATE users SET {', '.join(fields)} WHERE telegram_id = ?"
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        return cursor.rowcount > 0

    def get_user_stats(self, telegram_id: int) -> Optional[Dict]:
        """Получить статистику пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT
                u.*,
                COUNT(DISTINCT p.id) as total_predictions,
                COUNT(DISTINCT CASE WHEN p.is_correct = 1 THEN p.id END) as correct_predictions,
                COUNT(DISTINCT ua.achievement_code) as achievements_count
            FROM users u
            LEFT JOIN predictions p ON u.id = p.user_id
            LEFT JOIN user_achievements ua ON u.id = ua.user_id
            WHERE u.telegram_id = ?
            GROUP BY u.id
        ''', (telegram_id,))

        user = cursor.fetchone()
        conn.close()

        return dict(user) if user else None

    def add_points(self, telegram_id: int, points: int) -> int:
        """Добавить очки пользователю"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE users
            SET points = points + ?
            WHERE telegram_id = ?
        ''', (points, telegram_id))

        cursor.execute('SELECT points FROM users WHERE telegram_id = ?', (telegram_id,))
        new_points = cursor.fetchone()['points']

        conn.commit()
        conn.close()
        return new_points

    # === Методы для работы с прогнозами ===

    def save_prediction(self, user_id: int, match_id: str, prediction: Dict) -> bool:
        """Сохранить прогноз"""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute('''
                INSERT OR REPLACE INTO predictions
                (user_id, match_id, home_team, away_team, predicted_outcome,
                 predicted_score_home, predicted_score_away, confidence)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user_id,
                match_id,
                prediction['home_team'],
                prediction['away_team'],
                prediction['predicted_outcome'],
                prediction.get('predicted_score_home'),
                prediction.get('predicted_score_away'),
                prediction.get('confidence', 0.5)
            ))
            conn.commit()
            success = True
        except Exception as e:
            print(f"Error saving prediction: {e}")
            success = False
        finally:
            conn.close()

        return success

    def get_user_predictions(self, telegram_id: int, limit: int = 10) -> List[Dict]:
        """Получить прогнозы пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT p.* FROM predictions p
            JOIN users u ON p.user_id = u.id
            WHERE u.telegram_id = ?
            ORDER BY p.created_at DESC
            LIMIT ?
        ''', (telegram_id, limit))

        predictions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return predictions

    # === Методы для работы с достижениями ===

    def unlock_achievement(self, telegram_id: int, achievement_code: str) -> bool:
        """Разблокировать достижение"""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Получаем user_id
        cursor.execute('SELECT id FROM users WHERE telegram_id = ?', (telegram_id,))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return False

        try:
            cursor.execute('''
                INSERT INTO user_achievements (user_id, achievement_code)
                VALUES (?, ?)
            ''', (user['id'], achievement_code))
            conn.commit()
            success = True
        except sqlite3.IntegrityError:
            # Достижение уже разблокировано
            success = False
        finally:
            conn.close()

        return success

    def get_user_achievements(self, telegram_id: int) -> List[str]:
        """Получить достижения пользователя"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT ua.achievement_code FROM user_achievements ua
            JOIN users u ON ua.user_id = u.id
            WHERE u.telegram_id = ?
            ORDER BY ua.unlocked_at DESC
        ''', (telegram_id,))

        achievements = [row['achievement_code'] for row in cursor.fetchall()]
        conn.close()
        return achievements

    # === Методы для работы с таблицей лидеров ===

    def get_leaderboard(self, limit: int = 10) -> List[Dict]:
        """Получить таблицу лидеров"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT
                telegram_id,
                username,
                first_name,
                points,
                level,
                predictions_correct,
                predictions_total,
                CASE
                    WHEN predictions_total > 0
                    THEN CAST(predictions_correct AS REAL) / predictions_total * 100
                    ELSE 0
                END as accuracy
            FROM users
            ORDER BY points DESC
            LIMIT ?
        ''', (limit,))

        leaderboard = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return leaderboard

    # === Методы для работы с кэшем матчей ===

    def cache_match(self, match_data: Dict):
        """Сохранить матч в кэш"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO matches_cache
            (id, home_team, away_team, competition, kickoff_time, status,
             home_score, away_score, data)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            match_data['id'],
            match_data['home_team'],
            match_data['away_team'],
            match_data.get('competition'),
            match_data.get('kickoff_time'),
            match_data.get('status', 'SCHEDULED'),
            match_data.get('home_score'),
            match_data.get('away_score'),
            json.dumps(match_data)
        ))

        conn.commit()
        conn.close()

    def get_cached_matches(self, hours: int = 24) -> List[Dict]:
        """Получить закэшированные матчи"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM matches_cache
            WHERE datetime(updated_at) > datetime('now', ? || ' hours')
            ORDER BY kickoff_time
        ''', (-hours,))

        matches = []
        for row in cursor.fetchall():
            match = dict(row)
            if match['data']:
                match['data'] = json.loads(match['data'])
            matches.append(match)

        conn.close()
        return matches


# Глобальный экземпляр БД
db = SimpleSQLiteDB()