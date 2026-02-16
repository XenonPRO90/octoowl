"""
Современный генератор карточек для OctoOwl с улучшенным дизайном
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import io
import os
import math
import aiohttp
import asyncio
from pathlib import Path
from typing import Dict, Tuple, Optional, List
import hashlib
import json
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ModernCardGenerator:
    """Генератор красивых современных карточек для бота"""

    def __init__(self):
        self.base_path = Path(__file__).parent.parent / "assets"
        self.templates_path = self.base_path / "templates"
        self.fonts_path = self.base_path / "fonts"
        self.icons_path = self.base_path / "icons"
        self.team_logos_path = self.base_path / "team_logos"
        self.cache_path = self.base_path / "cache"

        # Создаем папки если их нет
        for path in [self.templates_path, self.fonts_path, self.icons_path,
                     self.team_logos_path, self.cache_path]:
            path.mkdir(parents=True, exist_ok=True)

        # Современная цветовая схема
        self.colors = {
            # Основные цвета
            'background': '#0A0E1B',      # Глубокий темно-синий
            'background_secondary': '#141823',  # Вторичный фон
            'card_bg': (20, 24, 35, 230),  # Полупрозрачный фон для карточек

            # Градиенты
            'gradient_primary_start': '#6366F1',  # Индиго
            'gradient_primary_end': '#EC4899',    # Розовый
            'gradient_secondary_start': '#10B981',  # Изумрудный
            'gradient_secondary_end': '#3B82F6',   # Синий

            # Основные цвета
            'primary': '#6366F1',         # Индиго
            'primary_light': '#818CF8',   # Светлый индиго
            'secondary': '#FF6B6B',       # Коралловый
            'accent': '#10B981',          # Изумрудный
            'success': '#34D399',         # Мятный зеленый
            'warning': '#FBBF24',         # Янтарный
            'danger': '#EF4444',          # Красный

            # Текст
            'text': '#F9FAFB',           # Почти белый
            'text_secondary': '#9CA3AF',  # Светло-серый
            'text_muted': '#6B7280',      # Приглушенный серый

            # Эффекты
            'shadow': (0, 0, 0, 100),     # Тень
            'glow': '#818CF8',            # Цвет свечения
        }

        # Размеры карточек
        self.sizes = {
            'welcome': (800, 600),
            'prediction': (800, 900),
            'share': (800, 800),
            'stats': (800, 500)
        }

        # Кеш для логотипов
        self.logo_cache = {}
        self.session = None

    async def __aenter__(self):
        """Асинхронный вход в контекст"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Асинхронный выход из контекста"""
        if self.session:
            await self.session.close()

    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        """Конвертировать hex в RGB"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def _get_font(self, size: int, bold: bool = False, font_type: str = "default") -> ImageFont:
        """Получить шрифт нужного размера с fallback"""
        fonts_to_try = []

        if font_type == "heading" and bold:
            fonts_to_try = [
                "/System/Library/Fonts/Avenir Next.ttc",
                "/System/Library/Fonts/Helvetica.ttc",
                "/Library/Fonts/Arial Bold.ttf",
            ]
        elif font_type == "heading":
            fonts_to_try = [
                "/System/Library/Fonts/Avenir Next.ttc",
                "/System/Library/Fonts/Helvetica.ttc",
                "/Library/Fonts/Arial.ttf",
            ]
        else:
            fonts_to_try = [
                "/System/Library/Fonts/Helvetica.ttc",
                "/Library/Fonts/Arial.ttf",
            ]

        for font_path in fonts_to_try:
            try:
                return ImageFont.truetype(font_path, size)
            except:
                continue

        # Fallback на дефолтный шрифт
        try:
            return ImageFont.load_default()
        except:
            return ImageFont.load_default()

    def _create_gradient_background(self, size: Tuple[int, int],
                                  start_color: str = None,
                                  end_color: str = None,
                                  direction: str = "vertical") -> Image.Image:
        """Создать красивый градиентный фон"""
        img = Image.new('RGBA', size)
        draw = ImageDraw.Draw(img)

        if not start_color:
            start_color = self.colors['gradient_primary_start']
        if not end_color:
            end_color = self.colors['gradient_primary_end']

        start_rgb = self._hex_to_rgb(start_color)
        end_rgb = self._hex_to_rgb(end_color)

        if direction == "vertical":
            for i in range(size[1]):
                ratio = i / size[1]
                r = int(start_rgb[0] * (1 - ratio) + end_rgb[0] * ratio)
                g = int(start_rgb[1] * (1 - ratio) + end_rgb[1] * ratio)
                b = int(start_rgb[2] * (1 - ratio) + end_rgb[2] * ratio)
                draw.rectangle([(0, i), (size[0], i + 1)], fill=(r, g, b))

        elif direction == "diagonal":
            for i in range(size[0] + size[1]):
                ratio = i / (size[0] + size[1])
                r = int(start_rgb[0] * (1 - ratio) + end_rgb[0] * ratio)
                g = int(start_rgb[1] * (1 - ratio) + end_rgb[1] * ratio)
                b = int(start_rgb[2] * (1 - ratio) + end_rgb[2] * ratio)

                # Диагональные линии
                if i < size[1]:
                    draw.line([(0, i), (min(i, size[0]), max(0, i - size[0]))],
                             fill=(r, g, b), width=3)
                else:
                    draw.line([(i - size[1], size[1]), (size[0], max(0, i - size[0]))],
                             fill=(r, g, b), width=3)

        elif direction == "radial":
            center_x, center_y = size[0] // 2, size[1] // 2
            max_radius = math.sqrt(center_x**2 + center_y**2)

            for radius in range(int(max_radius), 0, -2):
                ratio = radius / max_radius
                r = int(start_rgb[0] * ratio + end_rgb[0] * (1 - ratio))
                g = int(start_rgb[1] * ratio + end_rgb[1] * (1 - ratio))
                b = int(start_rgb[2] * ratio + end_rgb[2] * (1 - ratio))

                draw.ellipse(
                    [(center_x - radius, center_y - radius),
                     (center_x + radius, center_y + radius)],
                    fill=(r, g, b)
                )

        return img

    def _add_noise_texture(self, img: Image.Image, opacity: float = 0.05) -> Image.Image:
        """Добавить текстуру шума для глубины"""
        import random

        noise = Image.new('RGBA', img.size)
        pixels = noise.load()

        for x in range(img.width):
            for y in range(img.height):
                noise_val = random.randint(0, 255)
                pixels[x, y] = (noise_val, noise_val, noise_val, int(255 * opacity))

        return Image.alpha_composite(img.convert('RGBA'), noise)

    def _add_drop_shadow(self, img: Image.Image, offset: Tuple[int, int] = (5, 5),
                        blur_radius: int = 10, color: Tuple[int, int, int, int] = None) -> Image.Image:
        """Добавить тень к изображению"""
        if not color:
            color = self.colors['shadow']

        # Создаем изображение большего размера для тени
        total_width = img.width + abs(offset[0]) + blur_radius * 2
        total_height = img.height + abs(offset[1]) + blur_radius * 2

        shadow_img = Image.new('RGBA', (total_width, total_height), (0, 0, 0, 0))

        # Создаем тень
        shadow = Image.new('RGBA', img.size, color)
        shadow_img.paste(shadow, (blur_radius + offset[0], blur_radius + offset[1]))

        # Размываем тень
        shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(blur_radius))

        # Накладываем оригинальное изображение
        shadow_img.paste(img, (blur_radius, blur_radius), img)

        return shadow_img

    def _add_glow_effect(self, img: Image.Image, glow_color: str = None,
                        intensity: int = 3) -> Image.Image:
        """Добавить эффект свечения"""
        if not glow_color:
            glow_color = self.colors['glow']

        # Создаем копию для свечения
        glow = img.copy()

        # Увеличиваем яркость
        enhancer = ImageEnhance.Brightness(glow)
        glow = enhancer.enhance(1.5)

        # Размываем
        glow = glow.filter(ImageFilter.GaussianBlur(radius=intensity * 3))

        # Смешиваем с оригиналом
        return Image.blend(img, glow, alpha=0.3)

    def _create_glass_card(self, size: Tuple[int, int], corner_radius: int = 20) -> Image.Image:
        """Создать стеклянную карточку с эффектом прозрачности"""
        card = Image.new('RGBA', size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(card)

        # Полупрозрачный фон
        bg_color = self.colors['card_bg']

        # Рисуем скругленный прямоугольник
        self._draw_rounded_rectangle(draw, [(0, 0), size], corner_radius, bg_color)

        # Добавляем рамку
        self._draw_rounded_rectangle(draw, [(0, 0), size], corner_radius,
                                    fill=None, outline=(255, 255, 255, 50), width=2)

        # Добавляем blur эффект
        card = card.filter(ImageFilter.GaussianBlur(radius=1))

        return card

    def _draw_rounded_rectangle(self, draw: ImageDraw.Draw, xy, corner_radius: int,
                               fill=None, outline=None, width: int = 1):
        """Нарисовать скругленный прямоугольник"""
        upper_left_point = xy[0]
        bottom_right_point = xy[1]

        draw.pieslice(
            [upper_left_point, (upper_left_point[0] + corner_radius * 2,
             upper_left_point[1] + corner_radius * 2)],
            180, 270, fill=fill, outline=outline, width=width
        )
        draw.pieslice(
            [(bottom_right_point[0] - corner_radius * 2, upper_left_point[1]),
             (bottom_right_point[0], upper_left_point[1] + corner_radius * 2)],
            270, 360, fill=fill, outline=outline, width=width
        )
        draw.pieslice(
            [(upper_left_point[0], bottom_right_point[1] - corner_radius * 2),
             (upper_left_point[0] + corner_radius * 2, bottom_right_point[1])],
            90, 180, fill=fill, outline=outline, width=width
        )
        draw.pieslice(
            [(bottom_right_point[0] - corner_radius * 2,
              bottom_right_point[1] - corner_radius * 2), bottom_right_point],
            0, 90, fill=fill, outline=outline, width=width
        )

        draw.rectangle(
            [(upper_left_point[0], upper_left_point[1] + corner_radius),
             (bottom_right_point[0], bottom_right_point[1] - corner_radius)],
            fill=fill, outline=outline, width=width
        )
        draw.rectangle(
            [(upper_left_point[0] + corner_radius, upper_left_point[1]),
             (bottom_right_point[0] - corner_radius, bottom_right_point[1])],
            fill=fill, outline=outline, width=width
        )

    async def get_team_logo(self, team_name: str) -> Optional[Image.Image]:
        """Получить логотип команды с кешированием"""
        # Проверяем кеш в памяти
        if team_name in self.logo_cache:
            return self.logo_cache[team_name]

        # Проверяем кеш на диске
        cache_file = self.cache_path / f"{hashlib.md5(team_name.encode()).hexdigest()}.png"
        if cache_file.exists():
            logo = Image.open(cache_file)
            self.logo_cache[team_name] = logo
            return logo

        # Пытаемся загрузить из API
        logo = await self._download_team_logo(team_name)

        if not logo:
            # Создаем красивый плейсхолдер
            logo = self._create_team_placeholder(team_name)

        # Сохраняем в кеш
        if logo:
            logo.save(cache_file, 'PNG')
            self.logo_cache[team_name] = logo

        return logo

    async def _download_team_logo(self, team_name: str) -> Optional[Image.Image]:
        """Загрузить логотип команды из TheSportsDB API"""
        if not self.session:
            self.session = aiohttp.ClientSession()

        try:
            # TheSportsDB API (бесплатный)
            url = "https://www.thesportsdb.com/api/v1/json/3/searchteams.php"
            params = {"t": team_name}

            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    teams = data.get("teams", [])

                    if teams and len(teams) > 0:
                        logo_url = teams[0].get("strTeamBadge")
                        if logo_url:
                            # Загружаем изображение
                            async with self.session.get(logo_url) as img_response:
                                if img_response.status == 200:
                                    img_data = await img_response.read()
                                    logo = Image.open(io.BytesIO(img_data))

                                    # Изменяем размер до стандартного
                                    logo = logo.resize((150, 150), Image.Resampling.LANCZOS)

                                    # Конвертируем в RGBA если нужно
                                    if logo.mode != 'RGBA':
                                        logo = logo.convert('RGBA')

                                    return logo
        except Exception as e:
            logger.warning(f"Не удалось загрузить логотип для {team_name}: {e}")

        return None

    def _create_team_placeholder(self, team_name: str) -> Image.Image:
        """Создать красивый плейсхолдер для команды"""
        # Генерируем инициалы
        words = team_name.split()
        if len(words) >= 2:
            initials = words[0][0].upper() + words[1][0].upper()
        else:
            initials = team_name[:2].upper()

        # Создаем изображение
        size = (150, 150)
        img = Image.new('RGBA', size, (0, 0, 0, 0))

        # Генерируем цвет на основе имени команды
        hash_val = hashlib.md5(team_name.encode()).hexdigest()
        hue = int(hash_val[:2], 16) / 255 * 360

        # Создаем градиентный круг
        gradient = self._create_gradient_background(
            size,
            f"#{hash_val[:6]}",
            f"#{hash_val[6:12]}",
            "radial"
        )

        # Маска для круга
        mask = Image.new('L', size, 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse([(0, 0), size], fill=255)

        # Применяем маску
        result = Image.new('RGBA', size, (0, 0, 0, 0))
        result.paste(gradient, mask=mask)

        # Добавляем инициалы
        draw = ImageDraw.Draw(result)
        font = self._get_font(60, bold=True, font_type="heading")

        # Получаем размер текста для центрирования
        bbox = draw.textbbox((0, 0), initials, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        x = (size[0] - text_width) // 2
        y = (size[1] - text_height) // 2

        # Добавляем тень для текста
        shadow_offset = 2
        draw.text((x + shadow_offset, y + shadow_offset), initials,
                 fill=(0, 0, 0, 128), font=font)

        # Основной текст
        draw.text((x, y), initials, fill='white', font=font)

        return result

    def create_modern_welcome_card(self, user_name: str, user_id: int) -> io.BytesIO:
        """Создать современную карточку приветствия"""
        # Создаем градиентный фон
        img = self._create_gradient_background(
            self.sizes['welcome'],
            self.colors['gradient_primary_start'],
            self.colors['gradient_primary_end'],
            "diagonal"
        )

        # Добавляем шумовую текстуру
        img = self._add_noise_texture(img, opacity=0.03)

        # Создаем стеклянную карточку в центре
        card_width, card_height = 600, 400
        card = self._create_glass_card((card_width, card_height))

        # Добавляем тень к карточке
        card = self._add_drop_shadow(card)

        # Позиционируем карточку
        card_x = (self.sizes['welcome'][0] - card.width) // 2
        card_y = (self.sizes['welcome'][1] - card.height) // 2

        img.paste(card, (card_x, card_y), card)

        draw = ImageDraw.Draw(img)

        # Заголовок с эффектом glow
        title_font = self._get_font(56, bold=True, font_type="heading")
        title = "🦉🐙 OctoOwl"

        # Тень для заголовка
        draw.text((400, 80), title, fill=(0, 0, 0, 100),
                 font=title_font, anchor="mt")

        # Основной заголовок
        draw.text((398, 78), title, fill=self.colors['text'],
                 font=title_font, anchor="mt")

        # Приветствие
        welcome_font = self._get_font(42, font_type="heading")
        welcome_text = f"Привет, {user_name}!"

        # Центрируем приветствие в карточке
        welcome_y = card_y + 100

        # Тень
        draw.text((400, welcome_y + 2), welcome_text,
                 fill=(0, 0, 0, 80), font=welcome_font, anchor="mt")

        # Основной текст
        draw.text((400, welcome_y), welcome_text,
                 fill=self.colors['text'], font=welcome_font, anchor="mt")

        # Описание
        desc_font = self._get_font(28)
        description_lines = [
            "Мои 8 щупалец готовы",
            "предсказывать результаты матчей!"
        ]

        y_offset = welcome_y + 80
        for line in description_lines:
            draw.text((400, y_offset), line,
                     fill=self.colors['text_secondary'],
                     font=desc_font, anchor="mt")
            y_offset += 35

        # ID пользователя в красивой рамке
        id_font = self._get_font(24)
        id_text = f"ID: OWL{user_id:05d}"

        # Создаем badge для ID
        badge_width = 200
        badge_height = 40
        badge = Image.new('RGBA', (badge_width, badge_height), (0, 0, 0, 0))
        badge_draw = ImageDraw.Draw(badge)

        # Рисуем badge
        self._draw_rounded_rectangle(
            badge_draw,
            [(0, 0), (badge_width, badge_height)],
            corner_radius=20,
            fill=(*self._hex_to_rgb(self.colors['primary']), 180)
        )

        # Текст в badge
        badge_draw.text((badge_width // 2, badge_height // 2), id_text,
                       fill=self.colors['text'], font=id_font, anchor="mm")

        # Позиционируем badge
        badge_x = (self.sizes['welcome'][0] - badge_width) // 2
        badge_y = self.sizes['welcome'][1] - 100

        img.paste(badge, (badge_x, badge_y), badge)

        # Декоративные элементы - плавающие круги
        for i in range(5):
            x = 100 + i * 150
            y = 50 + (i % 2) * 100
            radius = 20 + i * 5
            opacity = 50 - i * 8

            circle = Image.new('RGBA', (radius * 2, radius * 2), (0, 0, 0, 0))
            circle_draw = ImageDraw.Draw(circle)
            circle_draw.ellipse(
                [(0, 0), (radius * 2, radius * 2)],
                fill=(*self._hex_to_rgb(self.colors['accent']), opacity)
            )

            img.paste(circle, (x, y), circle)

        # Сохраняем в BytesIO
        output = io.BytesIO()
        img.save(output, format='PNG', optimize=True)
        output.seek(0)

        return output

    def create_modern_prediction_card(self, home_team: str, away_team: str,
                                    home_score: int, away_score: int,
                                    home_prob: float, draw_prob: float, away_prob: float,
                                    confidence: float, competition: str = "Футбол",
                                    home_logo: Optional[Image.Image] = None,
                                    away_logo: Optional[Image.Image] = None) -> io.BytesIO:
        """Создать современную карточку прогноза с логотипами команд"""
        # Создаем фон с градиентом
        img = self._create_gradient_background(
            self.sizes['prediction'],
            self.colors['gradient_secondary_start'],
            self.colors['gradient_secondary_end'],
            "vertical"
        )

        # Добавляем текстуру
        img = self._add_noise_texture(img, opacity=0.02)

        draw = ImageDraw.Draw(img, 'RGBA')

        # Заголовок
        title_font = self._get_font(42, bold=True, font_type="heading")
        draw.text((400, 40), "🔮 Прогноз OctoOwl",
                 fill=self.colors['text'], font=title_font, anchor="mt")

        # Лига
        league_font = self._get_font(26)
        draw.text((400, 90), f"🏆 {competition}",
                 fill=self.colors['text_secondary'], font=league_font, anchor="mt")

        # === СЕКЦИЯ КОМАНД С ЛОГОТИПАМИ ===

        # Создаем карточки для команд
        team_card_height = 200
        team_card_width = 300
        y_teams = 150

        # Карточка домашней команды
        home_card = self._create_glass_card((team_card_width, team_card_height))
        home_card_x = 80

        # Карточка гостевой команды
        away_card = self._create_glass_card((team_card_width, team_card_height))
        away_card_x = 420

        # Добавляем карточки на основное изображение
        img.paste(home_card, (home_card_x, y_teams), home_card)
        img.paste(away_card, (away_card_x, y_teams), away_card)

        # Добавляем логотипы команд если есть
        logo_size = 100
        if home_logo:
            home_logo_resized = home_logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            logo_x = home_card_x + (team_card_width - logo_size) // 2
            logo_y = y_teams + 30
            img.paste(home_logo_resized, (logo_x, logo_y), home_logo_resized)

        if away_logo:
            away_logo_resized = away_logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            logo_x = away_card_x + (team_card_width - logo_size) // 2
            logo_y = y_teams + 30
            img.paste(away_logo_resized, (logo_x, logo_y), away_logo_resized)

        # Названия команд
        team_font = self._get_font(28, bold=True)

        # Домашняя команда
        draw.text((home_card_x + team_card_width // 2, y_teams + 150),
                 home_team[:15], fill=self.colors['text'],
                 font=team_font, anchor="mt")

        # Гостевая команда
        draw.text((away_card_x + team_card_width // 2, y_teams + 150),
                 away_team[:15], fill=self.colors['text'],
                 font=team_font, anchor="mt")

        # === СЧЕТ В ЦЕНТРЕ ===

        # Создаем центральный элемент для счета
        score_bg = Image.new('RGBA', (200, 100), (0, 0, 0, 0))
        score_draw = ImageDraw.Draw(score_bg)

        # Неоморфизм эффект для счета
        self._draw_rounded_rectangle(
            score_draw, [(0, 0), (200, 100)],
            corner_radius=25,
            fill=(*self._hex_to_rgb(self.colors['primary']), 200)
        )

        # Добавляем свечение
        score_bg = self._add_glow_effect(score_bg, self.colors['primary'])

        # Позиционируем счет
        score_x = 300
        score_y = 200
        img.paste(score_bg, (score_x, score_y), score_bg)

        # Текст счета
        score_font = self._get_font(64, bold=True, font_type="heading")
        score_text = f"{home_score} : {away_score}"
        draw.text((400, score_y + 50), score_text,
                 fill=self.colors['text'], font=score_font, anchor="mm")

        # === ВИЗУАЛИЗАЦИЯ ВЕРОЯТНОСТЕЙ ===

        prob_y = 400

        # Заголовок
        prob_title_font = self._get_font(24)
        draw.text((400, prob_y), "Вероятности исхода:",
                 fill=self.colors['text_secondary'], font=prob_title_font, anchor="mt")

        # Создаем круговую диаграмму
        chart_size = 180
        chart_x = 310
        chart_y = prob_y + 40

        # Фон для диаграммы
        chart_bg = Image.new('RGBA', (chart_size, chart_size), (0, 0, 0, 0))
        chart_draw = ImageDraw.Draw(chart_bg)

        # Рисуем круговую диаграмму
        total = 360
        start_angle = 0

        # Цвета для секторов
        sector_colors = [
            self.colors['success'],   # Победа домашней
            self.colors['warning'],    # Ничья
            self.colors['primary']     # Победа гостевой
        ]

        probs = [home_prob, draw_prob, away_prob]
        labels = [f"{home_team[:8]}", "Ничья", f"{away_team[:8]}"]

        for i, (prob, color, label) in enumerate(zip(probs, sector_colors, labels)):
            end_angle = start_angle + int(prob * total)

            # Рисуем сектор
            chart_draw.pieslice(
                [(10, 10), (chart_size - 10, chart_size - 10)],
                start_angle, end_angle,
                fill=self._hex_to_rgb(color),
                outline='white', width=2
            )

            start_angle = end_angle

        # Добавляем диаграмму
        img.paste(chart_bg, (chart_x, chart_y), chart_bg)

        # Легенда рядом с диаграммой
        legend_x = chart_x + chart_size + 30
        legend_y = chart_y + 20
        legend_font = self._get_font(20)

        for i, (prob, color, label) in enumerate(zip(probs, sector_colors, labels)):
            # Цветной квадрат
            square = Image.new('RGBA', (20, 20), self._hex_to_rgb(color))
            img.paste(square, (legend_x, legend_y + i * 35))

            # Текст
            draw.text((legend_x + 30, legend_y + i * 35 + 10),
                     f"{label}: {prob*100:.0f}%",
                     fill=self.colors['text'], font=legend_font, anchor="lm")

        # === ИНДИКАТОР УВЕРЕННОСТИ ===

        conf_y = 650

        # Заголовок
        conf_title_font = self._get_font(26)
        draw.text((400, conf_y), "Уверенность прогноза:",
                 fill=self.colors['text'], font=conf_title_font, anchor="mt")

        # Создаем спидометр-стиль индикатор
        gauge_width = 400
        gauge_height = 80
        gauge_x = 200
        gauge_y = conf_y + 40

        # Фон индикатора
        gauge_bg = Image.new('RGBA', (gauge_width, gauge_height), (0, 0, 0, 0))
        gauge_draw = ImageDraw.Draw(gauge_bg)

        # Рисуем фоновую полосу
        self._draw_rounded_rectangle(
            gauge_draw, [(0, 25), (gauge_width, 55)],
            corner_radius=15,
            fill=(*self._hex_to_rgb(self.colors['background_secondary']), 150)
        )

        # Рисуем заполненную часть
        fill_width = int(gauge_width * confidence)

        # Градиент для заполнения (от красного к зеленому)
        for i in range(fill_width):
            ratio = i / gauge_width
            if ratio < 0.33:
                color = self.colors['danger']
            elif ratio < 0.66:
                color = self.colors['warning']
            else:
                color = self.colors['success']

            gauge_draw.rectangle(
                [(i, 25), (i + 1, 55)],
                fill=self._hex_to_rgb(color)
            )

        # Скругляем края заполнения
        if fill_width > 30:
            gauge_draw.ellipse(
                [(fill_width - 30, 25), (fill_width, 55)],
                fill=self._hex_to_rgb(color)
            )

        img.paste(gauge_bg, (gauge_x, gauge_y), gauge_bg)

        # Процент уверенности
        conf_percent_font = self._get_font(32, bold=True)
        draw.text((400, gauge_y + 70), f"{confidence * 100:.0f}%",
                 fill=self.colors['text'], font=conf_percent_font, anchor="mt")

        # Звезды
        stars = "⭐" * int(confidence * 5)
        stars_font = self._get_font(28)
        draw.text((400, gauge_y + 110), stars,
                 fill=self.colors['warning'], font=stars_font, anchor="mt")

        # Футер
        footer_font = self._get_font(20)
        draw.text((400, 860), "@OctoOwlBot • Твой личный предсказатель",
                 fill=self.colors['text_muted'], font=footer_font, anchor="mt")

        # Декоративная рамка
        self._draw_rounded_rectangle(
            draw, [(15, 15), (785, 885)],
            corner_radius=30,
            outline=(*self._hex_to_rgb(self.colors['primary']), 100),
            width=3
        )

        # Сохраняем
        output = io.BytesIO()
        img.save(output, format='PNG', optimize=True)
        output.seek(0)

        return output

    def create_modern_share_card(self, home_team: str, away_team: str,
                                home_score: int, away_score: int,
                                analysis: Dict[str, str],
                                home_logo: Optional[Image.Image] = None,
                                away_logo: Optional[Image.Image] = None) -> io.BytesIO:
        """Создать современную карточку для шаринга"""
        # Instagram-style градиент
        img = self._create_gradient_background(
            self.sizes['share'],
            '#833AB4',  # Фиолетовый
            '#FD1D1D',  # Красный
            "diagonal"
        )

        # Добавляем полупрозрачный overlay
        overlay = Image.new('RGBA', self.sizes['share'], (0, 0, 0, 100))
        img = Image.alpha_composite(img.convert('RGBA'), overlay)

        draw = ImageDraw.Draw(img, 'RGBA')

        # Заголовок
        title_font = self._get_font(44, bold=True, font_type="heading")
        draw.text((400, 50), "🏆 МОЙ ПРОГНОЗ",
                 fill=self.colors['text'], font=title_font, anchor="mt")

        # Центральная карточка для матча
        match_card = self._create_glass_card((700, 300))
        match_card = self._add_drop_shadow(match_card, blur_radius=15)

        card_x = 50
        card_y = 120
        img.paste(match_card, (card_x, card_y), match_card)

        # Логотипы и команды
        logo_size = 80
        logo_y = card_y + 50

        # Домашняя команда
        if home_logo:
            home_logo_small = home_logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            img.paste(home_logo_small, (150, logo_y), home_logo_small)

        team_font = self._get_font(32, bold=True)
        draw.text((150 + logo_size // 2, logo_y + logo_size + 20),
                 home_team[:12], fill=self.colors['text'],
                 font=team_font, anchor="mt")

        # VS в центре
        vs_font = self._get_font(36)
        draw.text((400, logo_y + logo_size // 2), "VS",
                 fill=self.colors['text_secondary'], font=vs_font, anchor="mm")

        # Гостевая команда
        if away_logo:
            away_logo_small = away_logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS)
            img.paste(away_logo_small, (570, logo_y), away_logo_small)

        draw.text((570 + logo_size // 2, logo_y + logo_size + 20),
                 away_team[:12], fill=self.colors['text'],
                 font=team_font, anchor="mt")

        # Счет
        score_font = self._get_font(72, bold=True, font_type="heading")
        score_text = f"{home_score} : {away_score}"

        # Создаем glow эффект для счета
        for offset in [(2, 2), (-2, -2), (2, -2), (-2, 2)]:
            draw.text((400 + offset[0], card_y + 220 + offset[1]), score_text,
                     fill=(*self._hex_to_rgb(self.colors['primary']), 100),
                     font=score_font, anchor="mm")

        draw.text((400, card_y + 220), score_text,
                 fill=self.colors['text'], font=score_font, anchor="mm")

        # Мини-анализ
        analysis_y = 480
        analysis_font = self._get_font(22)

        draw.text((400, analysis_y), "Ключевые факторы:",
                 fill=self.colors['text'], font=self._get_font(26), anchor="mt")

        # Показываем первые 3 фактора
        y_offset = analysis_y + 40
        for i, (factor, value) in enumerate(list(analysis.items())[:3]):
            # Иконка
            icon = "✅"
            draw.text((120, y_offset), icon, fill=self.colors['success'],
                     font=analysis_font)

            # Текст (укороченный)
            text = f"{factor}: {value[:40]}..."
            draw.text((160, y_offset), text,
                     fill=self.colors['text_secondary'], font=analysis_font)

            y_offset += 35

        # CTA кнопка
        button_width = 400
        button_height = 70
        button_x = 200
        button_y = 660

        # Создаем 3D кнопку
        button = Image.new('RGBA', (button_width, button_height), (0, 0, 0, 0))
        button_draw = ImageDraw.Draw(button)

        # Тень кнопки
        self._draw_rounded_rectangle(
            button_draw, [(5, 5), (button_width, button_height)],
            corner_radius=35,
            fill=(0, 0, 0, 100)
        )

        # Основная кнопка
        self._draw_rounded_rectangle(
            button_draw, [(0, 0), (button_width - 5, button_height - 5)],
            corner_radius=35,
            fill=self._hex_to_rgb(self.colors['primary'])
        )

        img.paste(button, (button_x, button_y), button)

        # Текст кнопки
        cta_font = self._get_font(32, bold=True)
        draw.text((400, button_y + 35), "Сделай свой прогноз!",
                 fill=self.colors['text'], font=cta_font, anchor="mm")

        # Юзернейм бота
        bot_font = self._get_font(24)
        draw.text((400, button_y + 80), "@OctoOwlBot",
                 fill=self.colors['text_secondary'], font=bot_font, anchor="mt")

        # Хештеги
        hashtag_font = self._get_font(18)
        hashtags = f"#OctoOwl #{home_team.replace(' ', '')} #{away_team.replace(' ', '')}"
        draw.text((400, 770), hashtags,
                 fill=self.colors['text_muted'], font=hashtag_font, anchor="mt")

        # Сохраняем
        output = io.BytesIO()
        img.save(output, format='PNG', optimize=True)
        output.seek(0)

        return output


# Экспортируемые функции для обратной совместимости
modern_generator = ModernCardGenerator()

async def generate_modern_welcome_card(user_name: str, user_id: int) -> io.BytesIO:
    """Генерировать современную карточку приветствия"""
    return modern_generator.create_modern_welcome_card(user_name, user_id)

async def generate_modern_prediction_card(match_data: Dict) -> io.BytesIO:
    """Генерировать современную карточку прогноза"""
    async with ModernCardGenerator() as generator:
        # Получаем логотипы команд
        home_logo = await generator.get_team_logo(match_data['home_team'])
        away_logo = await generator.get_team_logo(match_data['away_team'])

        return generator.create_modern_prediction_card(
            home_team=match_data['home_team'],
            away_team=match_data['away_team'],
            home_score=match_data['home_score'],
            away_score=match_data['away_score'],
            home_prob=match_data['home_prob'],
            draw_prob=match_data['draw_prob'],
            away_prob=match_data['away_prob'],
            confidence=match_data['confidence'],
            competition=match_data.get('competition', 'Футбол'),
            home_logo=home_logo,
            away_logo=away_logo
        )

async def generate_modern_share_card(match_data: Dict, analysis: Dict) -> io.BytesIO:
    """Генерировать современную карточку для шаринга"""
    async with ModernCardGenerator() as generator:
        # Получаем логотипы команд
        home_logo = await generator.get_team_logo(match_data['home_team'])
        away_logo = await generator.get_team_logo(match_data['away_team'])

        return generator.create_modern_share_card(
            home_team=match_data['home_team'],
            away_team=match_data['away_team'],
            home_score=match_data['home_score'],
            away_score=match_data['away_score'],
            analysis=analysis,
            home_logo=home_logo,
            away_logo=away_logo
        )