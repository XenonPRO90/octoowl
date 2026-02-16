# Техническая спецификация OctoOwl Bot

## 1. Архитектура системы

### 1.1 Общая схема
```
┌─────────────────┐     ┌──────────────┐     ┌─────────────┐
│                 │     │              │     │             │
│  Telegram API   │────▶│  Bot Service │────▶│  PostgreSQL │
│                 │     │   (aiogram)  │     │             │
└─────────────────┘     └──────┬───────┘     └─────────────┘
                                │
                    ┌───────────┴───────────┐
                    ▼                       ▼
            ┌──────────────┐       ┌──────────────┐
            │              │       │              │
            │ Prediction   │       │   LLM API    │
            │   Engine     │       │  (OpenAI)    │
            │              │       │              │
            └──────┬───────┘       └──────────────┘
                   │
                   ▼
            ┌──────────────┐       ┌──────────────┐
            │              │       │              │
            │ Sports API   │       │    Redis     │
            │ (API-Football│       │   (Cache)    │
            │              │       │              │
            └──────────────┘       └──────────────┘
```

### 1.2 Компоненты

#### Bot Service (aiogram)
- Обработка команд Telegram
- Управление состояниями диалога
- Роутинг запросов
- Вирусные механики (sharing, рефералы)

#### Prediction Engine
- Расчёт Elo рейтингов
- Poisson модель для предсказаний
- Симуляция турнира (Monte Carlo)
- Калибровка вероятностей

#### Data Layer
- PostgreSQL: основное хранилище
- Redis: кэширование прогнозов и сессий
- Миграции через Alembic

#### External APIs
- API-Football: данные о матчах
- OpenAI API: генерация контента
- Telegram API: sharing и уведомления

## 2. Структура базы данных

### 2.1 Основные таблицы

```sql
-- Команды
CREATE TABLE teams (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(3) UNIQUE NOT NULL,
    elo_rating DECIMAL(6,2) DEFAULT 1500,
    region VARCHAR(50),
    flag_emoji VARCHAR(10),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Матчи
CREATE TABLE matches (
    id SERIAL PRIMARY KEY,
    external_id VARCHAR(50) UNIQUE,
    home_team_id INTEGER REFERENCES teams(id),
    away_team_id INTEGER REFERENCES teams(id),
    competition VARCHAR(100),
    match_date TIMESTAMP NOT NULL,
    status VARCHAR(20) DEFAULT 'scheduled',
    score_home INTEGER,
    score_away INTEGER,
    venue VARCHAR(200),
    round VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Прогнозы
CREATE TABLE predictions (
    id SERIAL PRIMARY KEY,
    match_id INTEGER REFERENCES matches(id),
    prob_home DECIMAL(4,3),
    prob_draw DECIMAL(4,3),
    prob_away DECIMAL(4,3),
    top_scores JSONB,
    key_factors JSONB,
    model_version VARCHAR(20),
    generated_at TIMESTAMP DEFAULT NOW()
);

-- Пользователи
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    telegram_id BIGINT UNIQUE NOT NULL,
    username VARCHAR(100),
    first_name VARCHAR(100),
    language_code VARCHAR(10) DEFAULT 'en',
    humor_level VARCHAR(20) DEFAULT 'light',
    timezone VARCHAR(50) DEFAULT 'UTC',
    created_at TIMESTAMP DEFAULT NOW(),
    last_active TIMESTAMP DEFAULT NOW()
);

-- Реферальная система
CREATE TABLE referrals (
    id SERIAL PRIMARY KEY,
    referrer_id INTEGER REFERENCES users(id),
    referee_id INTEGER REFERENCES users(id),
    referral_code VARCHAR(20) UNIQUE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Sharing и вирусность
CREATE TABLE shares (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    prediction_id INTEGER REFERENCES predictions(id),
    platform VARCHAR(20), -- telegram, twitter, instagram
    share_timestamp TIMESTAMP DEFAULT NOW()
);

-- История Elo рейтингов
CREATE TABLE elo_history (
    id SERIAL PRIMARY KEY,
    team_id INTEGER REFERENCES teams(id),
    match_id INTEGER REFERENCES matches(id),
    rating_before DECIMAL(6,2),
    rating_after DECIMAL(6,2),
    k_factor INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Симуляции турнира
CREATE TABLE tournament_simulations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    simulation_data JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Индексы для производительности
CREATE INDEX idx_matches_date ON matches(match_date);
CREATE INDEX idx_matches_teams ON matches(home_team_id, away_team_id);
CREATE INDEX idx_predictions_match ON predictions(match_id);
CREATE INDEX idx_users_telegram ON users(telegram_id);
CREATE INDEX idx_referrals_referrer ON referrals(referrer_id);
CREATE INDEX idx_shares_user ON shares(user_id);
```

### 2.2 Redis структура

```python
# Схема ключей Redis
CACHE_KEYS = {
    'prediction': 'prediction:{match_id}',          # TTL: 1 час
    'team_form': 'team_form:{team_id}',           # TTL: 6 часов
    'user_session': 'session:{telegram_id}',       # TTL: 24 часа
    'tournament_sim': 'sim:{simulation_id}',       # TTL: 1 час
    'api_quota': 'quota:{api_name}:{date}',       # TTL: до конца дня
    'referral_code': 'ref:{code}',                # TTL: без ограничения
}
```

## 3. API Endpoints (внутренние)

### 3.1 Prediction Service

```python
# GET /api/v1/predictions/{match_id}
Response = {
    "match_id": int,
    "probabilities": {
        "home": float,
        "draw": float,
        "away": float
    },
    "top_scores": [
        {"score": "1-0", "probability": 0.12},
        {"score": "1-1", "probability": 0.11},
        {"score": "2-1", "probability": 0.09}
    ],
    "factors": [
        {"type": "form", "impact": 0.05, "description": "..."},
        {"type": "h2h", "impact": -0.03, "description": "..."}
    ],
    "model_version": "v1.0.0",
    "generated_at": "2024-01-15T10:30:00Z"
}

# POST /api/v1/simulations/tournament
Request = {
    "tournament_id": "wc2026",
    "runs": 10000,
    "user_preferences": {
        "team_id": int  # опционально, для фокуса на команде
    }
}

Response = {
    "teams": [
        {
            "team_id": int,
            "team_name": str,
            "probabilities": {
                "group_stage": 1.0,
                "round_32": float,
                "round_16": float,
                "quarter_final": float,
                "semi_final": float,
                "final": float,
                "champion": float
            }
        }
    ],
    "simulation_id": str,
    "runs": int,
    "timestamp": str
}
```

## 4. Telegram Bot Commands

### 4.1 Основные команды

```python
COMMANDS = {
    'start': 'Начать работу с ботом',
    'help': 'Показать справку',
    'settings': 'Настройки (язык, юмор)',
    'match': 'Найти матч',
    'predict': 'Получить прогноз на матч',
    'team': 'Информация о команде',
    'simulate': 'Симулировать турнир',
    'today': 'Матчи сегодня',
    'tomorrow': 'Матчи завтра'
}
```

### 4.2 Inline клавиатуры

```python
# Клавиатура прогноза
prediction_keyboard = [
    [
        InlineKeyboardButton("📝 Сделать пост", callback_data=f"post:{match_id}"),
        InlineKeyboardButton("📤 Поделиться", callback_data=f"share:{match_id}")
    ],
    [
        InlineKeyboardButton("🔄 Обновить", callback_data=f"refresh:{match_id}"),
        InlineKeyboardButton("📊 Подробнее", callback_data=f"details:{match_id}")
    ],
    [
        InlineKeyboardButton("🏆 Симулировать турнир", callback_data=f"sim:{team_id}"),
        InlineKeyboardButton("👥 Пригласить друга", callback_data="invite")
    ]
]

# Клавиатура настроек юмора
humor_keyboard = [
    [InlineKeyboardButton("😐 Serious", callback_data="humor:serious")],
    [InlineKeyboardButton("😊 Light", callback_data="humor:light")],
    [InlineKeyboardButton("😈 Spicy", callback_data="humor:spicy")]
]
```

## 5. Модель предсказаний

### 5.1 Elo Rating System

```python
class EloRating:
    def __init__(self, k_factor=32):
        self.k_factor = k_factor

    def expected_score(self, rating_a, rating_b):
        """Ожидаемый результат команды A против B"""
        return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))

    def update_ratings(self, rating_a, rating_b, score_a):
        """
        Обновление рейтингов после матча
        score_a: 1 = победа, 0.5 = ничья, 0 = поражение
        """
        expected_a = self.expected_score(rating_a, rating_b)
        expected_b = self.expected_score(rating_b, rating_a)

        new_rating_a = rating_a + self.k_factor * (score_a - expected_a)
        new_rating_b = rating_b + self.k_factor * ((1 - score_a) - expected_b)

        return new_rating_a, new_rating_b
```

### 5.2 Poisson Model

```python
class PoissonPredictor:
    def __init__(self):
        self.home_advantage = 0.3  # преимущество хозяев

    def predict_goals(self, team_strength, opponent_strength, is_home=True):
        """Предсказание среднего количества голов"""
        base_goals = 1.5  # базовое среднее

        # Корректировка на силу команд
        strength_diff = (team_strength - opponent_strength) / 400
        expected_goals = base_goals * (1 + strength_diff)

        # Преимущество хозяев
        if is_home:
            expected_goals *= (1 + self.home_advantage)

        return max(0.1, expected_goals)  # минимум 0.1 гола

    def match_probabilities(self, lambda_home, lambda_away, max_goals=6):
        """Расчёт вероятностей всех счетов"""
        probabilities = {}

        for home_goals in range(max_goals):
            for away_goals in range(max_goals):
                prob = (
                    poisson.pmf(home_goals, lambda_home) *
                    poisson.pmf(away_goals, lambda_away)
                )
                probabilities[f"{home_goals}-{away_goals}"] = prob

        # Вероятности 1X2
        home_win = sum(p for s, p in probabilities.items()
                       if int(s[0]) > int(s[2]))
        draw = sum(p for s, p in probabilities.items()
                  if int(s[0]) == int(s[2]))
        away_win = sum(p for s, p in probabilities.items()
                      if int(s[0]) < int(s[2]))

        return {
            'home': home_win,
            'draw': draw,
            'away': away_win,
            'scores': probabilities
        }
```

### 5.3 Симуляция турнира

```python
class TournamentSimulator:
    def __init__(self, predictor, teams_data):
        self.predictor = predictor
        self.teams = teams_data

    def simulate_match(self, team_a, team_b, neutral=True):
        """Симуляция одного матча"""
        probs = self.predictor.get_probabilities(team_a, team_b, neutral)
        result = np.random.choice(['home', 'draw', 'away'],
                                 p=[probs['home'], probs['draw'], probs['away']])
        return result

    def simulate_tournament(self, n_simulations=10000):
        """Monte Carlo симуляция турнира"""
        results = defaultdict(lambda: defaultdict(int))

        for _ in range(n_simulations):
            tournament = self.run_single_tournament()
            for team, achievement in tournament.items():
                results[team][achievement] += 1

        # Нормализация в вероятности
        for team in results:
            for achievement in results[team]:
                results[team][achievement] /= n_simulations

        return results
```

## 6. Интеграция с LLM

### 6.1 Промпты для генерации контента

```python
PROMPTS = {
    'match_preview': """
    Ты - OctoOwl, умный и слегка ироничный футбольный аналитик.

    Данные матча:
    - Команды: {home_team} vs {away_team}
    - Вероятности: Победа хозяев {prob_home}%, ничья {prob_draw}%, победа гостей {prob_away}%
    - Топ-3 счёта: {top_scores}
    - Ключевые факторы: {factors}

    Настройки:
    - Уровень юмора: {humor_level}
    - Длина: {post_length} символов
    - Язык: {language}

    Создай пост-превью матча. Используй эмодзи умеренно.
    Если humor_level='spicy', добавь 1-2 дерзкие (но не токсичные) шутки.
    НЕ придумывай новые цифры, используй только предоставленные данные.
    """,

    'upset_scenario': """
    На основе данных матча опиши 2-3 реалистичных сценария,
    при которых аутсайдер может победить фаворита.
    Будь конкретен: какие игровые моменты должны произойти.
    """
}
```

### 6.2 Обработка ответов LLM

```python
class ContentGenerator:
    def __init__(self, llm_client):
        self.llm = llm_client

    async def generate_post(self, match_data, user_preferences):
        prompt = PROMPTS['match_preview'].format(**match_data, **user_preferences)

        response = await self.llm.complete(
            prompt=prompt,
            max_tokens=500,
            temperature=0.7 if user_preferences['humor_level'] == 'spicy' else 0.5
        )

        # Валидация: проверяем, что не появились новые цифры
        validated = self.validate_numbers(response.text, match_data)

        return validated

    def validate_numbers(self, text, original_data):
        """Проверка, что LLM не придумал новые цифры"""
        # Извлекаем все числа из текста
        numbers_in_text = re.findall(r'\d+\.?\d*%?', text)

        # Проверяем, что они есть в исходных данных
        for num in numbers_in_text:
            if not self.number_exists_in_data(num, original_data):
                # Заменяем на ближайшее корректное значение
                text = text.replace(num, self.find_closest_valid(num, original_data))

        return text
```

## 7. Вирусные механики

### 7.1 Реферальная система

```python
class ReferralSystem:
    def __init__(self):
        self.redis = redis_client

    async def generate_referral_code(self, user_id):
        """Генерация уникального реферального кода"""
        # Простой код на основе user_id
        code = f"OWL{user_id:05d}"

        # Сохраняем в Redis
        await self.redis.set(f"ref:{code}", user_id)

        return code

    async def process_referral(self, referee_id, referral_code):
        """Обработка реферальной регистрации"""
        # Получаем referrer_id из кода
        referrer_id = await self.redis.get(f"ref:{referral_code}")

        if not referrer_id:
            return False

        # Сохраняем связь в БД
        query = """
            INSERT INTO referrals (referrer_id, referee_id, referral_code)
            VALUES ($1, $2, $3)
        """
        await db.execute(query, int(referrer_id), referee_id, referral_code)

        # Награждаем обоих
        await self.grant_referral_bonus(referrer_id)
        await self.grant_welcome_bonus(referee_id)

        return True

    async def grant_referral_bonus(self, user_id):
        """Бонус за приглашение друга"""
        # Например, специальный статус или ачивка
        await self.add_achievement(user_id, "friend_magnet")
```

### 7.2 Sharing механики

```python
class SharingManager:
    async def generate_share_image(self, prediction_data):
        """Генерация картинки для шаринга"""
        from PIL import Image, ImageDraw, ImageFont

        # Создаём картинку
        img = Image.new('RGB', (1200, 630), color='#1a1a2e')
        draw = ImageDraw.Draw(img)

        # Добавляем логотип OctoOwl
        logo = Image.open('assets/octoowl_logo.png')
        img.paste(logo, (50, 50))

        # Добавляем текст прогноза
        font = ImageFont.truetype('assets/fonts/bold.ttf', 60)
        text = f"{prediction_data['home']} vs {prediction_data['away']}"
        draw.text((100, 200), text, fill='white', font=font)

        # Вероятности
        probs_text = f"🏠 {prediction_data['prob_home']}% | "
        probs_text += f"🤝 {prediction_data['prob_draw']}% | "
        probs_text += f"✈️ {prediction_data['prob_away']}%"
        draw.text((100, 300), probs_text, fill='#ffd700', font=font)

        # Watermark
        watermark_font = ImageFont.truetype('assets/fonts/regular.ttf', 30)
        draw.text((900, 570), '@OctoOwlBot', fill='#888', font=watermark_font)

        # Сохраняем
        filename = f"share_{prediction_data['match_id']}.png"
        img.save(f"temp/{filename}")

        return filename

    async def create_share_link(self, user_id, prediction_id):
        """Создание ссылки для шаринга"""
        # Генерируем картинку
        image = await self.generate_share_image(prediction_data)

        # Создаём текст для sharing
        text = f"""
🐙🦉 OctoOwl предсказывает!

{prediction_data['home']} vs {prediction_data['away']}

Мой прогноз:
🏆 Победит {prediction_data['favorite']} с вероятностью {prediction_data['max_prob']}%

Хочешь узнать больше?
👉 @OctoOwlBot

#OctoOwl #ЧМ2026 #Прогноз
"""

        # Трекаем sharing
        await self.track_share(user_id, prediction_id, 'telegram')

        return text, image
```

## 8. Deployment и DevOps

### 8.1 Docker configuration

```dockerfile
# Dockerfile
FROM python:3.12-slim

WORKDIR /app

# Установка зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода
COPY . .

# Запуск бота
CMD ["python", "-m", "bot.main"]
```

### 8.2 docker-compose.yml

```yaml
version: '3.8'

services:
  bot:
    build: .
    environment:
      - TELEGRAM_TOKEN=${TELEGRAM_TOKEN}
      - DATABASE_URL=postgresql://octoowl:password@db:5432/octoowl
      - REDIS_URL=redis://redis:6379
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - API_FOOTBALL_KEY=${API_FOOTBALL_KEY}
    depends_on:
      - db
      - redis
    restart: always
    volumes:
      - ./logs:/app/logs

  db:
    image: postgres:16-alpine
    environment:
      - POSTGRES_DB=octoowl
      - POSTGRES_USER=octoowl
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

### 8.3 Мониторинг

```python
# monitoring.py
import sentry_sdk
from sentry_sdk.integrations.asyncio import AsyncioIntegration

sentry_sdk.init(
    dsn="YOUR_SENTRY_DSN",
    integrations=[AsyncioIntegration()],
    traces_sample_rate=0.1,
    environment="production"
)

# Метрики для отслеживания
METRICS = {
    'predictions_generated': Counter('predictions_generated_total'),
    'affiliate_clicks': Counter('affiliate_clicks_total'),
    'api_calls': Counter('api_calls_total', ['api_name']),
    'cache_hits': Counter('cache_hits_total'),
    'response_time': Histogram('response_time_seconds'),
    'active_users': Gauge('active_users_count')
}
```

## 9. Безопасность

### 9.1 Защита API ключей

```python
# config.py
from pydantic import BaseSettings

class Settings(BaseSettings):
    telegram_token: str
    database_url: str
    redis_url: str
    openai_api_key: str
    api_football_key: str
    secret_key: str

    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'

settings = Settings()
```

### 9.2 Rate limiting

```python
class RateLimiter:
    def __init__(self, redis_client):
        self.redis = redis_client

    async def check_limit(self, user_id, limit=30, window=60):
        """Проверка лимита запросов (30 в минуту)"""
        key = f"rate:{user_id}"
        current = await self.redis.incr(key)

        if current == 1:
            await self.redis.expire(key, window)

        if current > limit:
            return False
        return True
```

### 9.3 Валидация входных данных

```python
from pydantic import BaseModel, validator

class PredictionRequest(BaseModel):
    match_id: int
    user_id: int

    @validator('match_id')
    def validate_match_id(cls, v):
        if v <= 0:
            raise ValueError('Invalid match_id')
        return v

class UserPreferences(BaseModel):
    language: str = 'en'
    humor_level: str = 'light'

    @validator('humor_level')
    def validate_humor(cls, v):
        if v not in ['serious', 'light', 'spicy']:
            raise ValueError('Invalid humor level')
        return v
```

## 10. Тестирование

### 10.1 Unit tests

```python
# tests/test_predictions.py
import pytest
from unittest.mock import Mock

class TestEloRating:
    def test_expected_score(self):
        elo = EloRating()
        # Команды с равным рейтингом
        assert elo.expected_score(1500, 1500) == 0.5
        # Фаворит против аутсайдера
        assert elo.expected_score(1600, 1400) > 0.7

    def test_rating_update(self):
        elo = EloRating(k_factor=32)
        # Победа фаворита
        new_a, new_b = elo.update_ratings(1600, 1400, 1)
        assert new_a < 1610  # небольшой прирост
        assert new_b > 1390  # небольшое падение

class TestPoissonModel:
    def test_match_probabilities(self):
        model = PoissonPredictor()
        probs = model.match_probabilities(1.5, 1.2)

        # Сумма вероятностей должна быть ~1
        total = probs['home'] + probs['draw'] + probs['away']
        assert 0.99 < total < 1.01

        # Хозяева должны быть фаворитами
        assert probs['home'] > probs['away']
```

### 10.2 Integration tests

```python
# tests/test_bot.py
import pytest
from aiogram.types import Message
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_predict_command():
    bot = Mock()
    message = Mock(spec=Message)
    message.text = "/predict Brazil Argentina"

    response = await handle_predict_command(message)

    assert "Вероятности" in response
    assert "Топ-3 счёта" in response
```

## 11. Производительность

### 11.1 Оптимизации

1. **Кэширование прогнозов**: Redis с TTL 1 час
2. **Batch processing**: обработка нескольких матчей одновременно
3. **Async I/O**: использование aiogram и asyncpg
4. **Connection pooling**: пулы соединений для БД
5. **CDN для статики**: картинки и файлы через CDN

### 11.2 Целевые метрики

- Время ответа бота: < 2 секунды
- Генерация прогноза: < 500мс
- Симуляция турнира: < 5 секунд
- Доступность: > 99.5%
- Concurrent users: до 10,000

## 12. Масштабирование

### 12.1 Горизонтальное масштабирование

```yaml
# docker-compose.scale.yml
services:
  bot:
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
```

### 12.2 Вертикальное масштабирование

- Увеличение размера инстансов при росте нагрузки
- Автоскейлинг на основе CPU/Memory метрик
- Dedicated база данных при > 100k пользователей