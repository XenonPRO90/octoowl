"""
HTML/CSS генератор современных карточек для OctoOwl
Создает красивые карточки через рендеринг HTML
"""

from html2image import Html2Image
import io
import os
import aiohttp
import asyncio
from pathlib import Path
from typing import Dict, Optional
import hashlib
import base64
import json
from datetime import datetime
import logging
from PIL import Image
import ssl
import certifi

logger = logging.getLogger(__name__)


class HTMLCardGenerator:
    """Генератор карточек через HTML/CSS рендеринг"""

    def __init__(self):
        self.base_path = Path(__file__).parent.parent / "assets"
        self.templates_path = self.base_path / "templates"
        self.temp_path = self.base_path / "temp"
        self.cache_path = self.base_path / "cache"

        # Создаем папки
        for path in [self.templates_path, self.temp_path, self.cache_path]:
            path.mkdir(parents=True, exist_ok=True)

        # Инициализируем html2image
        self.hti = Html2Image(
            output_path=str(self.temp_path),
            size=(800, 900)  # Дефолтный размер
        )

        # Кеш для логотипов
        self.logo_cache = {}
        self.session = None

    async def __aenter__(self):
        """Асинхронный вход"""
        # Создаем SSL контекст с сертификатами
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        connector = aiohttp.TCPConnector(ssl=ssl_context)
        self.session = aiohttp.ClientSession(connector=connector)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Асинхронный выход"""
        if self.session:
            await self.session.close()

    async def get_team_logo_base64(self, team_name: str) -> str:
        """Получить логотип команды в base64"""
        # Проверяем кеш в памяти
        if team_name in self.logo_cache:
            return self.logo_cache[team_name]

        # Проверяем кеш на диске
        cache_file = self.cache_path / f"{hashlib.md5(team_name.encode()).hexdigest()}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    cached_data = json.load(f)
                    # Проверяем, что кеш не старше 7 дней
                    if datetime.now().timestamp() - cached_data['timestamp'] < 7 * 24 * 3600:
                        data_url = cached_data['data_url']
                        self.logo_cache[team_name] = data_url
                        logger.info(f"Логотип для {team_name} загружен из кеша")
                        return data_url
            except Exception as e:
                logger.warning(f"Ошибка чтения кеша для {team_name}: {e}")

        # Пробуем загрузить
        logo_url = await self._fetch_logo_url(team_name)
        if logo_url:
            try:
                async with self.session.get(logo_url) as response:
                    if response.status == 200:
                        img_data = await response.read()
                        base64_str = base64.b64encode(img_data).decode()
                        mime_type = response.headers.get('content-type', 'image/png')
                        data_url = f"data:{mime_type};base64,{base64_str}"

                        # Сохраняем в кеш памяти
                        self.logo_cache[team_name] = data_url

                        # Сохраняем в кеш на диск
                        try:
                            with open(cache_file, 'w') as f:
                                json.dump({
                                    'team_name': team_name,
                                    'data_url': data_url,
                                    'timestamp': datetime.now().timestamp()
                                }, f)
                            logger.info(f"Логотип для {team_name} сохранен в кеш")
                        except Exception as e:
                            logger.warning(f"Не удалось сохранить кеш для {team_name}: {e}")

                        return data_url
            except Exception as e:
                logger.warning(f"Не удалось загрузить логотип для {team_name}: {e}")

        # Возвращаем плейсхолдер
        return self._generate_placeholder_logo(team_name)

    async def _fetch_logo_url(self, team_name: str) -> Optional[str]:
        """Получить URL логотипа из API"""
        if not self.session:
            ssl_context = ssl.create_default_context(cafile=certifi.where())
            connector = aiohttp.TCPConnector(ssl=ssl_context)
            self.session = aiohttp.ClientSession(connector=connector)

        # Варианты названий команд для поиска
        # Сначала пробуем оригинальное название, потом альтернативы
        name_variants = [team_name]

        # Добавляем альтернативные названия для известных команд
        alternatives = {
            "Man United": ["Manchester United", "Man Utd", "MUFC"],
            "Manchester United": ["Man United", "Man Utd", "MUFC"],
            "Man City": ["Manchester City", "MCFC"],
            "Manchester City": ["Man City", "MCFC"],
            "Tottenham": ["Tottenham Hotspur", "Spurs"],
            "PSG": ["Paris Saint-Germain", "Paris SG", "Paris Saint Germain"],
            "Paris Saint-Germain": ["PSG", "Paris SG"],
            "Bayern": ["Bayern Munich", "FC Bayern München"],
            "Bayern Munich": ["Bayern", "FC Bayern München"],
            "Barca": ["Barcelona", "FC Barcelona"],
            "Barcelona": ["Barca", "FC Barcelona"],
            "Real": ["Real Madrid", "Real Madrid CF"],
            "Real Madrid": ["Real", "Real Madrid CF"],
            "Atletico": ["Atletico Madrid", "Atlético Madrid"],
            "Inter": ["Inter Milan", "Internazionale"],
            "Milan": ["AC Milan", "Milan"],
            "AC Milan": ["Milan", "AC Milan"],
            "Roma": ["AS Roma", "Roma"],
            "AS Roma": ["Roma", "AS Roma"],
            "Napoli": ["SSC Napoli", "Napoli"],
            "SSC Napoli": ["Napoli", "SSC Napoli"],
            # Juventus - в API просто "Juventus" без FC!
            "Juventus FC": ["Juventus", "Juve", "Juventus Turin"],
            "Juventus": ["Juve", "Juventus Turin"]
        }

        if team_name in alternatives:
            name_variants.extend(alternatives[team_name])

        # Пробуем каждый вариант названия
        for variant in name_variants:
            try:
                url = "https://www.thesportsdb.com/api/v1/json/3/searchteams.php"
                params = {"t": variant}

                async with self.session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        teams = data.get("teams", [])
                        if teams and len(teams) > 0:
                            # Пробуем разные варианты полей для логотипа
                            team_data = teams[0]
                            badge_url = team_data.get('strBadge', '') or team_data.get('strTeamBadge', '')
                            if badge_url:
                                logger.info(f"Найден логотип для {team_name} (вариант: {variant})")
                                return badge_url
            except Exception as e:
                logger.warning(f"Ошибка при поиске логотипа для {variant}: {e}")
                continue

        logger.warning(f"Логотип не найден для {team_name} после проверки всех вариантов")
        return None

    def _generate_placeholder_logo(self, team_name: str) -> str:
        """Генерировать SVG плейсхолдер для команды"""
        # Генерируем инициалы
        words = team_name.split()
        initials = ''.join([w[0].upper() for w in words[:2]]) if len(words) >= 2 else team_name[:2].upper()

        # Генерируем цвет на основе имени
        hash_val = hashlib.md5(team_name.encode()).hexdigest()
        color1 = f"#{hash_val[:6]}"
        color2 = f"#{hash_val[6:12]}"

        # SVG плейсхолдер
        svg = f'''
        <svg width="150" height="150" xmlns="http://www.w3.org/2000/svg">
            <defs>
                <linearGradient id="grad_{hash_val[:6]}" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" style="stop-color:{color1};stop-opacity:1" />
                    <stop offset="100%" style="stop-color:{color2};stop-opacity:1" />
                </linearGradient>
            </defs>
            <circle cx="75" cy="75" r="75" fill="url(#grad_{hash_val[:6]})" />
            <text x="75" y="75" font-family="Arial Black" font-size="48" fill="white"
                  text-anchor="middle" dominant-baseline="middle">{initials}</text>
        </svg>
        '''

        # Конвертируем в base64
        svg_base64 = base64.b64encode(svg.encode()).decode()
        return f"data:image/svg+xml;base64,{svg_base64}"

    def generate_prediction_html(self, home_team: str, away_team: str,
                                home_score: int, away_score: int,
                                home_prob: float, draw_prob: float, away_prob: float,
                                confidence: float, competition: str,
                                home_logo: str, away_logo: str) -> str:
        """Генерировать HTML для карточки прогноза"""

        html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&display=swap');

                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}

                body {{
                    font-family: 'Inter', sans-serif;
                    width: 800px;
                    height: 900px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    position: relative;
                    overflow: hidden;
                }}

                /* Анимированный фон */
                .bg-animation {{
                    position: absolute;
                    width: 200%;
                    height: 200%;
                    top: -50%;
                    left: -50%;
                    background: url('data:image/svg+xml,<svg width="60" height="60" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M 60 0 L 0 0 0 60" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="1"/></pattern></defs><rect width="100%" height="100%" fill="url(%23grid)"/></svg>');
                    animation: slide 20s linear infinite;
                }}

                @keyframes slide {{
                    0% {{ transform: translate(0, 0); }}
                    100% {{ transform: translate(60px, 60px); }}
                }}

                .container {{
                    width: 760px;
                    height: 860px;
                    background: rgba(255, 255, 255, 0.95);
                    border-radius: 30px;
                    box-shadow: 0 25px 50px rgba(0, 0, 0, 0.15);
                    padding: 40px;
                    position: relative;
                    backdrop-filter: blur(10px);
                }}

                /* Header */
                .header {{
                    text-align: center;
                    margin-bottom: 30px;
                }}

                .title {{
                    font-size: 36px;
                    font-weight: 900;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    margin-bottom: 10px;
                }}

                .competition {{
                    font-size: 18px;
                    color: #64748b;
                    font-weight: 600;
                    text-transform: uppercase;
                    letter-spacing: 2px;
                }}

                /* Teams Section */
                .teams-section {{
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin: 40px 0;
                    position: relative;
                }}

                .team {{
                    flex: 1;
                    text-align: center;
                }}

                .team-logo {{
                    width: 120px;
                    height: 120px;
                    border-radius: 50%;
                    object-fit: contain;
                    padding: 10px;
                    background: white;
                    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
                    margin: 0 auto 15px;
                }}

                .team-name {{
                    font-size: 20px;
                    font-weight: 700;
                    color: #1e293b;
                    margin-top: 10px;
                }}

                .vs {{
                    position: absolute;
                    left: 50%;
                    top: 40%;
                    transform: translate(-50%, -50%);
                    font-size: 24px;
                    font-weight: 900;
                    color: #cbd5e1;
                    background: white;
                    width: 60px;
                    height: 60px;
                    border-radius: 50%;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
                }}

                /* Score Section */
                .score-section {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    border-radius: 20px;
                    padding: 30px;
                    margin: 30px 0;
                    box-shadow: 0 15px 35px rgba(102, 126, 234, 0.3);
                }}

                .score {{
                    font-size: 72px;
                    font-weight: 900;
                    color: white;
                    text-align: center;
                    text-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
                }}

                .score-label {{
                    text-align: center;
                    color: rgba(255, 255, 255, 0.8);
                    font-size: 14px;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    margin-top: 10px;
                }}

                /* Probabilities */
                .probabilities {{
                    margin: 30px 0;
                }}

                .prob-title {{
                    font-size: 16px;
                    font-weight: 600;
                    color: #64748b;
                    margin-bottom: 20px;
                    text-align: center;
                }}

                .prob-item {{
                    margin-bottom: 20px;
                }}

                .prob-header {{
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 8px;
                }}

                .prob-label {{
                    font-size: 14px;
                    font-weight: 600;
                    color: #475569;
                }}

                .prob-value {{
                    font-size: 14px;
                    font-weight: 700;
                    color: #1e293b;
                }}

                .prob-bar {{
                    width: 100%;
                    height: 12px;
                    background: #e2e8f0;
                    border-radius: 100px;
                    overflow: hidden;
                    position: relative;
                }}

                .prob-fill {{
                    height: 100%;
                    border-radius: 100px;
                    transition: width 0.5s ease;
                    position: relative;
                    overflow: hidden;
                }}

                .prob-fill::after {{
                    content: '';
                    position: absolute;
                    top: 0;
                    left: -100%;
                    width: 100%;
                    height: 100%;
                    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3), transparent);
                    animation: shimmer 2s infinite;
                }}

                @keyframes shimmer {{
                    0% {{ left: -100%; }}
                    100% {{ left: 100%; }}
                }}

                .home-fill {{ background: linear-gradient(90deg, #10b981, #34d399); }}
                .draw-fill {{ background: linear-gradient(90deg, #f59e0b, #fbbf24); }}
                .away-fill {{ background: linear-gradient(90deg, #8b5cf6, #a78bfa); }}

                /* Confidence */
                .confidence {{
                    text-align: center;
                    margin: 30px 0;
                    padding: 25px;
                    background: #f8fafc;
                    border-radius: 15px;
                }}

                .confidence-title {{
                    font-size: 16px;
                    font-weight: 600;
                    color: #64748b;
                    margin-bottom: 15px;
                }}

                .confidence-meter {{
                    width: 100%;
                    height: 30px;
                    background: #e2e8f0;
                    border-radius: 100px;
                    overflow: hidden;
                    position: relative;
                    margin-bottom: 10px;
                }}

                .confidence-fill {{
                    height: 100%;
                    background: linear-gradient(90deg, #ef4444, #f59e0b, #10b981);
                    width: {confidence * 100}%;
                    border-radius: 100px;
                    position: relative;
                }}

                .confidence-value {{
                    font-size: 28px;
                    font-weight: 900;
                    color: #1e293b;
                    margin-top: 10px;
                }}

                .stars {{
                    font-size: 24px;
                    color: #fbbf24;
                    margin-top: 5px;
                }}

                /* Footer */
                .footer {{
                    position: absolute;
                    bottom: 20px;
                    left: 0;
                    right: 0;
                    text-align: center;
                    color: #94a3b8;
                    font-size: 14px;
                }}

                .brand {{
                    font-weight: 700;
                    color: #667eea;
                }}
            </style>
        </head>
        <body>
            <div class="bg-animation"></div>
            <div class="container">
                <div class="header">
                    <div class="title">🔮 Прогноз OctoOwl</div>
                    <div class="competition">{competition}</div>
                </div>

                <div class="teams-section">
                    <div class="team">
                        <img src="{home_logo}" class="team-logo" alt="{home_team}">
                        <div class="team-name">{home_team}</div>
                    </div>
                    <div class="vs">VS</div>
                    <div class="team">
                        <img src="{away_logo}" class="team-logo" alt="{away_team}">
                        <div class="team-name">{away_team}</div>
                    </div>
                </div>

                <div class="score-section">
                    <div class="score">{home_score} : {away_score}</div>
                    <div class="score-label">Прогнозируемый счет</div>
                </div>

                <div class="probabilities">
                    <div class="prob-title">Вероятности исхода</div>

                    <div class="prob-item">
                        <div class="prob-header">
                            <span class="prob-label">Победа {home_team[:15]}</span>
                            <span class="prob-value">{int(home_prob * 100)}%</span>
                        </div>
                        <div class="prob-bar">
                            <div class="prob-fill home-fill" style="width: {home_prob * 100}%"></div>
                        </div>
                    </div>

                    <div class="prob-item">
                        <div class="prob-header">
                            <span class="prob-label">Ничья</span>
                            <span class="prob-value">{int(draw_prob * 100)}%</span>
                        </div>
                        <div class="prob-bar">
                            <div class="prob-fill draw-fill" style="width: {draw_prob * 100}%"></div>
                        </div>
                    </div>

                    <div class="prob-item">
                        <div class="prob-header">
                            <span class="prob-label">Победа {away_team[:15]}</span>
                            <span class="prob-value">{int(away_prob * 100)}%</span>
                        </div>
                        <div class="prob-bar">
                            <div class="prob-fill away-fill" style="width: {away_prob * 100}%"></div>
                        </div>
                    </div>
                </div>

                <div class="confidence">
                    <div class="confidence-title">Уверенность прогноза</div>
                    <div class="confidence-meter">
                        <div class="confidence-fill"></div>
                    </div>
                    <div class="confidence-value">{int(confidence * 100)}%</div>
                    <div class="stars">{'⭐' * int(confidence * 5)}</div>
                </div>

                <div class="footer">
                    <span class="brand">@OctoOwlBot</span> • Твой личный предсказатель
                </div>
            </div>
        </body>
        </html>
        '''
        return html

    async def create_html_prediction_card(self, home_team: str, away_team: str,
                                         home_score: int, away_score: int,
                                         home_prob: float, draw_prob: float, away_prob: float,
                                         confidence: float, competition: str = "Футбол") -> io.BytesIO:
        """Создать карточку прогноза через HTML рендеринг"""

        # Получаем логотипы в base64
        home_logo = await self.get_team_logo_base64(home_team)
        away_logo = await self.get_team_logo_base64(away_team)

        # Генерируем HTML
        html = self.generate_prediction_html(
            home_team, away_team,
            home_score, away_score,
            home_prob, draw_prob, away_prob,
            confidence, competition,
            home_logo, away_logo
        )

        # Рендерим в изображение
        filename = f"prediction_{datetime.now().timestamp()}.png"
        self.hti.screenshot(html_str=html, save_as=filename, size=(800, 900))

        # Читаем файл
        image_path = self.temp_path / filename
        with open(image_path, 'rb') as f:
            image_data = f.read()

        # Удаляем временный файл
        try:
            os.remove(image_path)
        except:
            pass

        # Возвращаем как BytesIO
        return io.BytesIO(image_data)

    def generate_welcome_html(self, user_name: str, user_id: int) -> str:
        """Генерировать HTML для карточки приветствия"""

        html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&display=swap');

                * {{
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }}

                body {{
                    font-family: 'Inter', sans-serif;
                    width: 800px;
                    height: 600px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    position: relative;
                    overflow: hidden;
                }}

                /* Animated background */
                .circles {{
                    position: absolute;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    overflow: hidden;
                }}

                .circles li {{
                    position: absolute;
                    display: block;
                    list-style: none;
                    width: 20px;
                    height: 20px;
                    background: rgba(255, 255, 255, 0.2);
                    animation: animate 25s linear infinite;
                    bottom: -150px;
                }}

                .circles li:nth-child(1) {{
                    left: 25%;
                    width: 80px;
                    height: 80px;
                    animation-delay: 0s;
                }}

                .circles li:nth-child(2) {{
                    left: 10%;
                    width: 20px;
                    height: 20px;
                    animation-delay: 2s;
                    animation-duration: 12s;
                }}

                .circles li:nth-child(3) {{
                    left: 70%;
                    width: 20px;
                    height: 20px;
                    animation-delay: 4s;
                }}

                @keyframes animate {{
                    0% {{
                        transform: translateY(0) rotate(0deg);
                        opacity: 1;
                        border-radius: 0;
                    }}
                    100% {{
                        transform: translateY(-1000px) rotate(720deg);
                        opacity: 0;
                        border-radius: 50%;
                    }}
                }}

                .container {{
                    width: 700px;
                    height: 500px;
                    background: rgba(255, 255, 255, 0.95);
                    border-radius: 30px;
                    box-shadow: 0 25px 50px rgba(0, 0, 0, 0.15);
                    padding: 60px;
                    position: relative;
                    backdrop-filter: blur(10px);
                    text-align: center;
                }}

                .octopus {{
                    font-size: 100px;
                    margin-bottom: 20px;
                    animation: bounce 2s infinite;
                }}

                @keyframes bounce {{
                    0%, 100% {{ transform: translateY(0); }}
                    50% {{ transform: translateY(-20px); }}
                }}

                .welcome {{
                    font-size: 42px;
                    font-weight: 900;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    margin-bottom: 20px;
                }}

                .description {{
                    font-size: 20px;
                    color: #64748b;
                    line-height: 1.6;
                    margin-bottom: 30px;
                }}

                .user-badge {{
                    display: inline-block;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 12px 30px;
                    border-radius: 100px;
                    font-weight: 600;
                    font-size: 16px;
                    box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);
                }}

                .footer {{
                    position: absolute;
                    bottom: 30px;
                    left: 0;
                    right: 0;
                    text-align: center;
                    color: #94a3b8;
                    font-size: 14px;
                }}
            </style>
        </head>
        <body>
            <ul class="circles">
                <li></li>
                <li></li>
                <li></li>
            </ul>
            <div class="container">
                <div class="octopus">🦉🐙</div>
                <div class="welcome">Привет, {user_name}!</div>
                <div class="description">
                    Мои 8 щупалец готовы<br>
                    предсказывать результаты матчей!
                </div>
                <div class="user-badge">ID: OWL{user_id:05d}</div>
                <div class="footer">@OctoOwlBot • Твой личный предсказатель</div>
            </div>
        </body>
        </html>
        '''
        return html

    async def create_html_welcome_card(self, user_name: str, user_id: int) -> io.BytesIO:
        """Создать карточку приветствия через HTML"""

        # Генерируем HTML
        html = self.generate_welcome_html(user_name, user_id)

        # Рендерим в изображение
        filename = f"welcome_{datetime.now().timestamp()}.png"
        self.hti.screenshot(html_str=html, save_as=filename, size=(800, 600))

        # Читаем файл
        image_path = self.temp_path / filename
        with open(image_path, 'rb') as f:
            image_data = f.read()

        # Удаляем временный файл
        try:
            os.remove(image_path)
        except:
            pass

        return io.BytesIO(image_data)


# Экспортируемые функции
async def generate_html_prediction_card(match_data: Dict) -> io.BytesIO:
    """Генерировать HTML карточку прогноза"""
    generator = HTMLCardGenerator()
    return await generator.create_html_prediction_card(
        home_team=match_data['home_team'],
        away_team=match_data['away_team'],
        home_score=match_data['home_score'],
        away_score=match_data['away_score'],
        home_prob=match_data['home_prob'],
        draw_prob=match_data['draw_prob'],
        away_prob=match_data['away_prob'],
        confidence=match_data['confidence'],
        competition=match_data.get('competition', 'Футбол')
    )

async def generate_html_welcome_card(user_name: str, user_id: int) -> io.BytesIO:
    """Генерировать HTML карточку приветствия"""
    generator = HTMLCardGenerator()
    return await generator.create_html_welcome_card(user_name, user_id)