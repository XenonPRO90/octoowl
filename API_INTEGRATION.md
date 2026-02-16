# План интеграции API для OctoOwl

## Обзор необходимых интеграций

1. **Sports Data API** - данные о матчах, командах, результатах
2. **LLM API** - генерация контента и объяснений
3. **Telegram Bot API** - интерфейс бота
4. **Affiliate APIs** - трекинг конверсий
5. **Monitoring APIs** - мониторинг и аналитика

## 1. Sports Data APIs

### 1.1 API-Football (Рекомендуемый выбор)

**URL**: https://api-football-v1.p.rapidapi.com/v3/

**Стоимость**: $19.99/месяц (Basic план)
- 100 запросов/день
- Покрытие всех топ-лиг
- Live данные
- Исторические данные

**Ключевые endpoints**:

```python
class APIFootballClient:
    BASE_URL = "https://api-football-v1.p.rapidapi.com/v3"

    def __init__(self, api_key):
        self.headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "api-football-v1.p.rapidapi.com"
        }

    async def get_fixtures(self, date, league_id=None):
        """Получить матчи на дату"""
        endpoint = f"{self.BASE_URL}/fixtures"
        params = {
            "date": date,  # YYYY-MM-DD
            "league": league_id,  # 1 for World Cup
            "season": 2026
        }
        return await self._request(endpoint, params)

    async def get_teams(self, league_id):
        """Получить команды турнира"""
        endpoint = f"{self.BASE_URL}/teams"
        params = {
            "league": league_id,
            "season": 2026
        }
        return await self._request(endpoint, params)

    async def get_standings(self, league_id):
        """Получить турнирную таблицу"""
        endpoint = f"{self.BASE_URL}/standings"
        params = {
            "league": league_id,
            "season": 2026
        }
        return await self._request(endpoint, params)

    async def get_h2h(self, team1_id, team2_id):
        """История встреч команд"""
        endpoint = f"{self.BASE_URL}/fixtures/headtohead"
        params = {
            "h2h": f"{team1_id}-{team2_id}",
            "last": 10
        }
        return await self._request(endpoint, params)

    async def get_team_statistics(self, team_id, league_id):
        """Статистика команды"""
        endpoint = f"{self.BASE_URL}/teams/statistics"
        params = {
            "team": team_id,
            "league": league_id,
            "season": 2026
        }
        return await self._request(endpoint, params)
```

**Пример ответа**:

```json
{
    "fixture": {
        "id": 123456,
        "date": "2026-06-14T15:00:00+00:00",
        "venue": {
            "name": "MetLife Stadium",
            "city": "New York"
        }
    },
    "teams": {
        "home": {
            "id": 26,
            "name": "Brazil",
            "logo": "https://media.api-sports.io/football/teams/26.png"
        },
        "away": {
            "id": 27,
            "name": "Argentina",
            "logo": "https://media.api-sports.io/football/teams/27.png"
        }
    },
    "goals": {
        "home": null,
        "away": null
    }
}
```

### 1.2 Football-Data.org (Альтернатива)

**URL**: https://api.football-data.org/v4/

**Стоимость**: €12/месяц
- 100 запросов/день
- Хорошее покрытие европейских лиг
- Простой API

```python
class FootballDataClient:
    BASE_URL = "https://api.football-data.org/v4"

    def __init__(self, api_key):
        self.headers = {
            "X-Auth-Token": api_key
        }

    async def get_competitions(self):
        """Список турниров"""
        return await self._request(f"{self.BASE_URL}/competitions")

    async def get_matches(self, competition_id, dateFrom=None, dateTo=None):
        """Матчи турнира"""
        endpoint = f"{self.BASE_URL}/competitions/{competition_id}/matches"
        params = {}
        if dateFrom:
            params['dateFrom'] = dateFrom
        if dateTo:
            params['dateTo'] = dateTo
        return await self._request(endpoint, params)
```

### 1.3 Бесплатные альтернативы для MVP

#### OpenLigaDB
```python
class OpenLigaDBClient:
    BASE_URL = "https://api.openligadb.de"

    async def get_match_data(self, league, season):
        """Бесплатные данные (ограниченное покрытие)"""
        endpoint = f"{self.BASE_URL}/getmatchdata/{league}/{season}"
        return await self._request(endpoint)
```

## 2. LLM APIs

### 2.1 OpenAI API (GPT-4)

**Стоимость**: ~$0.03 per 1K tokens

```python
class OpenAIContentGenerator:
    def __init__(self, api_key):
        self.client = AsyncOpenAI(api_key=api_key)

    async def generate_match_preview(self, match_data, user_preferences):
        """Генерация превью матча"""
        prompt = self._build_prompt(match_data, user_preferences)

        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=500
        )

        return response.choices[0].message.content

    def _build_prompt(self, match_data, preferences):
        return f"""
        Create a match preview for {match_data['home']} vs {match_data['away']}.

        Data:
        - Probabilities: Home {match_data['prob_home']}%, Draw {match_data['prob_draw']}%, Away {match_data['prob_away']}%
        - Top scores: {match_data['top_scores']}
        - Key factors: {match_data['factors']}

        User preferences:
        - Language: {preferences['language']}
        - Humor level: {preferences['humor_level']}
        - Length: {preferences['post_length']} characters

        Style: You are OctoOwl, a witty football analyst octopus-owl hybrid.
        """
```

### 2.2 Claude API (Anthropic)

**Стоимость**: ~$0.024 per 1K tokens

```python
class ClaudeContentGenerator:
    def __init__(self, api_key):
        self.client = AsyncAnthropic(api_key=api_key)

    async def generate_content(self, prompt, max_tokens=500):
        response = await self.client.completions.create(
            model="claude-3-sonnet-20240229",
            prompt=prompt,
            max_tokens_to_sample=max_tokens,
            temperature=0.7
        )
        return response.completion
```

### 2.3 Локальные модели (для экономии)

```python
class LocalLLMGenerator:
    """Использование Llama 2 или Mistral локально"""

    def __init__(self, model_path):
        self.model = AutoModelForCausalLM.from_pretrained(model_path)
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)

    async def generate(self, prompt, max_length=500):
        inputs = self.tokenizer(prompt, return_tensors="pt")
        outputs = self.model.generate(
            inputs["input_ids"],
            max_length=max_length,
            temperature=0.7
        )
        return self.tokenizer.decode(outputs[0], skip_special_tokens=True)
```

## 3. Telegram Bot API

### 3.1 aiogram 3.x

```python
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup

class TelegramBot:
    def __init__(self, token):
        self.bot = Bot(token=token)
        self.dp = Dispatcher()
        self.router = Router()
        self.setup_handlers()

    def setup_handlers(self):
        """Регистрация обработчиков"""
        self.router.message(Command("start"))(self.cmd_start)
        self.router.message(Command("predict"))(self.cmd_predict)
        self.router.message(Command("team"))(self.cmd_team)
        self.router.callback_query(lambda c: c.data.startswith("bet:"))(
            self.handle_bet_click
        )

    async def cmd_start(self, message: Message):
        """Обработчик /start"""
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔮 Прогнозы", callback_data="menu:predictions")],
            [InlineKeyboardButton(text="🏆 Симулятор", callback_data="menu:simulator")],
            [InlineKeyboardButton(text="⚙️ Настройки", callback_data="menu:settings")]
        ])

        await message.answer(
            "🦉🐙 Привет! Я OctoOwl - твой гид по ЧМ 2026!\n\n"
            "Выбери, что тебя интересует:",
            reply_markup=keyboard
        )

    async def cmd_predict(self, message: Message):
        """Обработчик /predict"""
        # Парсим команду
        args = message.text.split()[1:]
        if len(args) < 2:
            await message.answer("Использование: /predict Команда1 Команда2")
            return

        # Получаем прогноз
        prediction = await self.prediction_service.get_prediction(args[0], args[1])

        # Формируем ответ
        text = self.format_prediction(prediction)
        keyboard = self.create_prediction_keyboard(prediction)

        await message.answer(text, reply_markup=keyboard, parse_mode="Markdown")

    async def handle_bet_click(self, callback_query):
        """Обработка клика на партнёрскую ссылку"""
        match_id = callback_query.data.split(":")[1]

        # Трекаем клик
        await self.track_affiliate_click(
            callback_query.from_user.id,
            match_id
        )

        # Генерируем ссылку
        link = await self.generate_affiliate_link(
            callback_query.from_user.id,
            match_id
        )

        await callback_query.answer(
            "📱 Открываю букмекера...",
            url=link
        )
```

### 3.2 Webhook vs Polling

```python
# Webhook (для production)
async def setup_webhook(bot: Bot, webhook_url: str):
    await bot.set_webhook(
        webhook_url,
        allowed_updates=["message", "callback_query"],
        drop_pending_updates=True
    )

# Polling (для разработки)
async def start_polling(dp: Dispatcher, bot: Bot):
    await dp.start_polling(bot, drop_pending_updates=True)
```

## 4. Партнёрские API

### 4.1 Bet365 Affiliate API

```python
class Bet365AffiliateAPI:
    BASE_URL = "https://affiliates.bet365.com/api"

    def __init__(self, affiliate_id, api_key):
        self.affiliate_id = affiliate_id
        self.api_key = api_key

    async def get_conversions(self, date_from, date_to):
        """Получить конверсии за период"""
        endpoint = f"{self.BASE_URL}/conversions"
        params = {
            "affiliate_id": self.affiliate_id,
            "date_from": date_from,
            "date_to": date_to
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        return await self._request(endpoint, params, headers)

    async def validate_click(self, click_id):
        """Проверить статус клика"""
        endpoint = f"{self.BASE_URL}/clicks/{click_id}"
        return await self._request(endpoint)
```

### 4.2 Postback tracking

```python
class PostbackHandler:
    """Обработчик postback от партнёров"""

    async def handle_postback(self, request):
        """
        Пример postback URL:
        https://our-api.com/postback?
        click_id={click_id}&
        conversion_id={conversion_id}&
        amount={amount}
        """
        data = request.query_params

        # Валидируем подпись
        if not self.validate_signature(data):
            return {"status": "error", "message": "Invalid signature"}

        # Обновляем конверсию
        await self.db.execute("""
            UPDATE affiliate_clicks
            SET
                converted = true,
                conversion_timestamp = NOW(),
                conversion_amount = $1
            WHERE click_id = $2
        """, data['amount'], data['click_id'])

        return {"status": "success"}
```

## 5. Мониторинг и аналитика

### 5.1 Sentry (Error tracking)

```python
import sentry_sdk
from sentry_sdk.integrations.asyncio import AsyncioIntegration

sentry_sdk.init(
    dsn="https://xxx@sentry.io/yyy",
    integrations=[
        AsyncioIntegration(),
    ],
    traces_sample_rate=0.1,
    profiles_sample_rate=0.1,
)

# Использование
try:
    result = await risky_operation()
except Exception as e:
    sentry_sdk.capture_exception(e)
    raise
```

### 5.2 Prometheus метрики

```python
from prometheus_client import Counter, Histogram, Gauge

# Определяем метрики
predictions_counter = Counter(
    'predictions_total',
    'Total number of predictions generated'
)

prediction_time = Histogram(
    'prediction_generation_seconds',
    'Time to generate prediction'
)

active_users = Gauge(
    'active_users',
    'Number of active users'
)

# Использование
@prediction_time.time()
async def generate_prediction(match_id):
    predictions_counter.inc()
    # ... генерация прогноза
```

### 5.3 Google Analytics

```python
class GoogleAnalyticsTracker:
    def __init__(self, measurement_id, api_secret):
        self.measurement_id = measurement_id
        self.api_secret = api_secret
        self.url = f"https://www.google-analytics.com/mp/collect"

    async def track_event(self, user_id, event_name, params=None):
        """Отправка события в GA4"""
        payload = {
            "client_id": str(user_id),
            "events": [{
                "name": event_name,
                "params": params or {}
            }]
        }

        await self.http_client.post(
            self.url,
            params={
                "measurement_id": self.measurement_id,
                "api_secret": self.api_secret
            },
            json=payload
        )
```

## 6. Rate Limiting и кэширование

### 6.1 Rate Limiter

```python
class RateLimiter:
    def __init__(self, redis_client):
        self.redis = redis_client

    async def check_limit(self, api_name, limit, window):
        """Проверка лимита API"""
        key = f"ratelimit:{api_name}:{datetime.now().strftime('%Y%m%d%H')}"
        current = await self.redis.incr(key)

        if current == 1:
            await self.redis.expire(key, window)

        if current > limit:
            raise RateLimitExceeded(f"API {api_name} limit exceeded")

        return limit - current  # оставшиеся запросы
```

### 6.2 Кэширование

```python
class APICache:
    def __init__(self, redis_client):
        self.redis = redis_client

    async def get_or_fetch(self, key, fetch_func, ttl=3600):
        """Получить из кэша или загрузить"""
        # Пробуем получить из кэша
        cached = await self.redis.get(key)
        if cached:
            return json.loads(cached)

        # Загружаем данные
        data = await fetch_func()

        # Сохраняем в кэш
        await self.redis.setex(
            key,
            ttl,
            json.dumps(data)
        )

        return data

# Использование
async def get_match_data(match_id):
    return await cache.get_or_fetch(
        f"match:{match_id}",
        lambda: api_football.get_fixture(match_id),
        ttl=300  # 5 минут
    )
```

## 7. Обработка ошибок

### 7.1 Retry логика

```python
from tenacity import retry, stop_after_attempt, wait_exponential

class APIClient:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10)
    )
    async def make_request(self, url, params=None):
        """Запрос с автоматическими повторами"""
        try:
            response = await self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                # Rate limit - ждём дольше
                raise RateLimitError()
            elif e.response.status_code >= 500:
                # Серверная ошибка - повторяем
                raise
            else:
                # Клиентская ошибка - не повторяем
                raise ValueError(f"API error: {e.response.status_code}")
```

### 7.2 Fallback стратегии

```python
class DataProvider:
    def __init__(self):
        self.primary = APIFootballClient()
        self.fallback = FootballDataClient()

    async def get_match_data(self, match_id):
        """Получение данных с fallback"""
        try:
            return await self.primary.get_fixture(match_id)
        except Exception as e:
            logger.warning(f"Primary API failed: {e}")

            try:
                return await self.fallback.get_match(match_id)
            except Exception as e2:
                logger.error(f"Fallback API also failed: {e2}")

                # Последний вариант - из БД
                return await self.get_from_database(match_id)
```

## 8. Безопасность API

### 8.1 Хранение ключей

```python
# .env файл
API_FOOTBALL_KEY=xxx
OPENAI_API_KEY=sk-xxx
TELEGRAM_TOKEN=123:ABC
BET365_AFFILIATE_ID=xxx

# config.py
from pydantic import BaseSettings, SecretStr

class Settings(BaseSettings):
    api_football_key: SecretStr
    openai_api_key: SecretStr
    telegram_token: SecretStr
    bet365_affiliate_id: str

    class Config:
        env_file = '.env'
        case_sensitive = False

settings = Settings()
```

### 8.2 API Key rotation

```python
class APIKeyManager:
    def __init__(self, keys):
        self.keys = keys
        self.current_index = 0

    def get_current_key(self):
        """Получить текущий ключ"""
        return self.keys[self.current_index]

    def rotate(self):
        """Переключиться на следующий ключ"""
        self.current_index = (self.current_index + 1) % len(self.keys)
        logger.info(f"Rotated to API key {self.current_index}")
```

## 9. Тестирование интеграций

### 9.1 Mock API для тестов

```python
class MockAPIFootball:
    async def get_fixture(self, fixture_id):
        """Mock ответ для тестов"""
        return {
            "fixture": {
                "id": fixture_id,
                "date": "2026-06-14T15:00:00+00:00"
            },
            "teams": {
                "home": {"id": 1, "name": "Test Team 1"},
                "away": {"id": 2, "name": "Test Team 2"}
            }
        }

# В тестах
@pytest.fixture
def mock_api():
    return MockAPIFootball()

async def test_prediction_generation(mock_api):
    prediction_service = PredictionService(api_client=mock_api)
    result = await prediction_service.generate(fixture_id=123)
    assert result['home'] + result['draw'] + result['away'] == pytest.approx(1.0)
```

### 9.2 Integration tests

```python
@pytest.mark.integration
async def test_real_api_connection():
    """Тест реального подключения к API"""
    client = APIFootballClient(api_key=TEST_API_KEY)

    # Тестовый запрос
    result = await client.get_competitions()

    assert result is not None
    assert 'response' in result
    assert len(result['response']) > 0
```

## 10. Оптимизация производительности

### 10.1 Batch запросы

```python
class BatchAPIClient:
    async def get_multiple_fixtures(self, fixture_ids):
        """Получение нескольких матчей одним запросом"""
        tasks = [
            self.get_fixture(fid)
            for fid in fixture_ids
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Обработка результатов
        successful = []
        for result in results:
            if not isinstance(result, Exception):
                successful.append(result)
            else:
                logger.error(f"Failed to fetch fixture: {result}")

        return successful
```

### 10.2 Connection pooling

```python
import httpx

class APIClientPool:
    def __init__(self, max_connections=10):
        self.client = httpx.AsyncClient(
            limits=httpx.Limits(
                max_connections=max_connections,
                max_keepalive_connections=5
            ),
            timeout=httpx.Timeout(10.0)
        )

    async def request(self, method, url, **kwargs):
        return await self.client.request(method, url, **kwargs)

    async def close(self):
        await self.client.aclose()
```

## Заключение

Правильная интеграция API - ключ к успеху проекта. Основные принципы:
1. Всегда имейте fallback варианты
2. Кэшируйте агрессивно
3. Обрабатывайте ошибки gracefully
4. Мониторьте использование и лимиты
5. Защищайте API ключи

При следовании этому плану, интеграция всех необходимых API займёт около 2 недель.