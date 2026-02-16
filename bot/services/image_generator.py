"""
Генератор карточек для прогнозов OctoOwl
"""

from PIL import Image, ImageDraw, ImageFont
import io
import os
from datetime import datetime
from typing import Dict, Tuple, Optional
import requests
from pathlib import Path

class CardGenerator:
    """Генератор красивых карточек для бота"""

    def __init__(self):
        self.base_path = Path(__file__).parent.parent / "assets"
        self.templates_path = self.base_path / "templates"
        self.fonts_path = self.base_path / "fonts"
        self.icons_path = self.base_path / "icons"
        self.team_logos_path = self.base_path / "team_logos"

        # Создаем папки если их нет
        for path in [self.templates_path, self.fonts_path, self.icons_path, self.team_logos_path]:
            path.mkdir(parents=True, exist_ok=True)

        # Цвета OctoOwl
        self.colors = {
            'background': '#1a1d29',
            'primary': '#5865F2',  # Discord-like purple
            'secondary': '#FFA500',  # Orange
            'success': '#00D26A',
            'danger': '#F23F43',
            'text': '#FFFFFF',
            'text_secondary': '#B5BAC1'
        }

        # Размеры карточек
        self.sizes = {
            'welcome': (800, 600),
            'prediction': (800, 900),
            'share': (800, 800)
        }

    def _get_font(self, size: int, bold: bool = False) -> ImageFont:
        """Получить шрифт нужного размера"""
        try:
            # Попробуем использовать системные шрифты
            if bold:
                font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
            else:
                font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
        except:
            # Fallback на дефолтный шрифт
            font = ImageFont.load_default()
        return font

    def _download_team_logo(self, team_name: str) -> Optional[Image.Image]:
        """Скачать логотип команды"""
        # Для примера используем заглушку
        # В реальности здесь будет запрос к API для получения логотипов
        return None

    def _create_gradient_background(self, size: Tuple[int, int]) -> Image.Image:
        """Создать градиентный фон"""
        img = Image.new('RGB', size, color='#1a1d29')
        draw = ImageDraw.Draw(img)

        # Простой градиент сверху вниз
        for i in range(size[1]):
            # Градиент от темно-синего к черному
            r = int(26 * (1 - i/size[1]) + 10)
            g = int(29 * (1 - i/size[1]) + 10)
            b = int(41 * (1 - i/size[1]) + 20)
            draw.rectangle([(0, i), (size[0], i+1)], fill=(r, g, b))

        return img

    def create_welcome_card(self, user_name: str, user_id: int) -> io.BytesIO:
        """Создать карточку приветствия"""
        # Создаем изображение
        img = self._create_gradient_background(self.sizes['welcome'])
        draw = ImageDraw.Draw(img)

        # Заголовок
        title_font = self._get_font(72, bold=True)
        title = "🦉🐙 OctoOwl"
        draw.text((400, 50), title, fill=self.colors['text'],
                 font=title_font, anchor="mt")

        # Приветствие
        welcome_font = self._get_font(48)
        welcome_text = f"Привет, {user_name}!"
        draw.text((400, 200), welcome_text, fill=self.colors['text'],
                 font=welcome_font, anchor="mt")

        # Описание
        desc_font = self._get_font(32)
        description = "Мои 8 щупалец готовы\nпредсказывать результаты матчей!"
        # Для multiline text нельзя использовать anchor, рисуем построчно
        lines = description.split('\n')
        y_offset = 300
        for line in lines:
            draw.text((400, y_offset), line,
                     fill=self.colors['text_secondary'],
                     font=desc_font, anchor="mt")
            y_offset += 40

        # ID пользователя
        id_font = self._get_font(24)
        id_text = f"ID: OWL{user_id:05d}"
        draw.text((400, 500), id_text, fill=self.colors['secondary'],
                 font=id_font, anchor="mt")

        # Добавляем рамку
        draw.rectangle([(20, 20), (780, 580)], outline=self.colors['primary'], width=3)

        # Сохраняем в BytesIO
        output = io.BytesIO()
        img.save(output, format='PNG')
        output.seek(0)

        return output

    def create_prediction_card(self,
                              home_team: str,
                              away_team: str,
                              home_score: int,
                              away_score: int,
                              home_prob: float,
                              draw_prob: float,
                              away_prob: float,
                              confidence: float,
                              competition: str = "Футбол") -> io.BytesIO:
        """Создать карточку прогноза"""
        # Создаем изображение
        img = self._create_gradient_background(self.sizes['prediction'])
        draw = ImageDraw.Draw(img)

        # Заголовок
        title_font = self._get_font(48, bold=True)
        draw.text((400, 40), "🔮 Прогноз OctoOwl",
                 fill=self.colors['text'], font=title_font, anchor="mt")

        # Лига
        league_font = self._get_font(28)
        draw.text((400, 100), f"🏆 {competition}",
                 fill=self.colors['secondary'], font=league_font, anchor="mt")

        # Команды и счет
        teams_font = self._get_font(42, bold=True)
        score_font = self._get_font(72, bold=True)

        # Домашняя команда
        draw.text((200, 200), home_team[:12],
                 fill=self.colors['text'], font=teams_font, anchor="mt")

        # Счет
        score_text = f"{home_score} : {away_score}"
        draw.text((400, 200), score_text,
                 fill=self.colors['primary'], font=score_font, anchor="mt")

        # Гостевая команда
        draw.text((600, 200), away_team[:12],
                 fill=self.colors['text'], font=teams_font, anchor="mt")

        # Разделитель
        draw.line([(50, 300), (750, 300)], fill=self.colors['text_secondary'], width=2)

        # Вероятности
        prob_font = self._get_font(28)
        y_prob = 350

        # Функция для рисования progress bar
        def draw_progress_bar(y_pos: int, label: str, value: float, color: str):
            draw.text((80, y_pos), label, fill=self.colors['text'], font=prob_font)
            # Progress bar background
            draw.rectangle([(250, y_pos-15), (650, y_pos+15)],
                          fill='#2b2f3a', outline=None)
            # Progress bar fill
            fill_width = int(400 * value)
            if fill_width > 0:
                draw.rectangle([(250, y_pos-15), (250+fill_width, y_pos+15)],
                              fill=color, outline=None)
            # Percentage
            draw.text((680, y_pos), f"{value*100:.0f}%",
                     fill=self.colors['text'], font=prob_font)

        # Победа домашней
        draw_progress_bar(y_prob, f"Победа {home_team[:8]}", home_prob, self.colors['success'])
        y_prob += 80

        # Ничья
        draw_progress_bar(y_prob, "Ничья", draw_prob, self.colors['secondary'])
        y_prob += 80

        # Победа гостевой
        draw_progress_bar(y_prob, f"Победа {away_team[:8]}", away_prob, self.colors['primary'])

        # Уверенность
        conf_y = 650
        conf_font = self._get_font(32)
        draw.text((400, conf_y), "Уверенность:",
                 fill=self.colors['text'], font=conf_font, anchor="mt")

        # Звезды уверенности
        stars = "⭐" * int(confidence * 5)
        draw.text((400, conf_y + 50), stars,
                 fill=self.colors['secondary'], font=conf_font, anchor="mt")

        # Футер
        footer_font = self._get_font(24)
        draw.text((400, 850), "@OctoOwlBot",
                 fill=self.colors['text_secondary'], font=footer_font, anchor="mt")

        # Рамка
        draw.rectangle([(20, 20), (780, 880)], outline=self.colors['primary'], width=3)

        # Сохраняем
        output = io.BytesIO()
        img.save(output, format='PNG')
        output.seek(0)

        return output

    def create_share_card(self,
                         home_team: str,
                         away_team: str,
                         home_score: int,
                         away_score: int,
                         analysis: Dict[str, str]) -> io.BytesIO:
        """Создать карточку для шаринга"""
        # Создаем изображение
        img = self._create_gradient_background(self.sizes['share'])
        draw = ImageDraw.Draw(img)

        # Заголовок
        title_font = self._get_font(48, bold=True)
        draw.text((400, 40), "🏆 МОЙ ПРОГНОЗ",
                 fill=self.colors['text'], font=title_font, anchor="mt")

        # Команды
        teams_font = self._get_font(36, bold=True)
        y_teams = 150

        # Домашняя команда
        draw.text((200, y_teams), home_team[:12],
                 fill=self.colors['text'], font=teams_font, anchor="mt")

        # VS
        vs_font = self._get_font(28)
        draw.text((400, y_teams), "VS",
                 fill=self.colors['text_secondary'], font=vs_font, anchor="mt")

        # Гостевая команда
        draw.text((600, y_teams), away_team[:12],
                 fill=self.colors['text'], font=teams_font, anchor="mt")

        # Счет
        score_font = self._get_font(96, bold=True)
        score_text = f"{home_score} : {away_score}"
        draw.text((400, 250), score_text,
                 fill=self.colors['primary'], font=score_font, anchor="mt")

        # Разделитель
        draw.line([(50, 350), (750, 350)], fill=self.colors['text_secondary'], width=2)

        # Анализ 8 щупалец (первые 3)
        analysis_font = self._get_font(24)
        y_analysis = 400

        draw.text((400, y_analysis), "Анализ 8 щупалец:",
                 fill=self.colors['text'], font=self._get_font(32), anchor="mt")
        y_analysis += 60

        # Показываем первые 3 фактора
        for i, (factor, value) in enumerate(list(analysis.items())[:3]):
            text = f"✅ {factor}: {value[:30]}"
            draw.text((100, y_analysis), text,
                     fill=self.colors['text_secondary'], font=analysis_font)
            y_analysis += 40

        # CTA
        cta_font = self._get_font(28)
        draw.text((400, 650), "Сделай свой прогноз:",
                 fill=self.colors['text'], font=cta_font, anchor="mt")
        draw.text((400, 700), "@OctoOwlBot",
                 fill=self.colors['primary'], font=self._get_font(36, bold=True), anchor="mt")

        # Хештеги
        hashtag_font = self._get_font(20)
        hashtags = f"#OctoOwl #{home_team.replace(' ', '')} #{away_team.replace(' ', '')}"
        draw.text((400, 760), hashtags,
                 fill=self.colors['text_secondary'], font=hashtag_font, anchor="mt")

        # Рамка
        draw.rectangle([(20, 20), (780, 780)], outline=self.colors['primary'], width=3)

        # Сохраняем
        output = io.BytesIO()
        img.save(output, format='PNG')
        output.seek(0)

        return output


# Функции для быстрого доступа
card_generator = CardGenerator()

def generate_welcome_card(user_name: str, user_id: int) -> io.BytesIO:
    """Генерировать карточку приветствия"""
    return card_generator.create_welcome_card(user_name, user_id)

def generate_prediction_card(match_data: Dict) -> io.BytesIO:
    """Генерировать карточку прогноза"""
    return card_generator.create_prediction_card(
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

def generate_share_card(match_data: Dict, analysis: Dict) -> io.BytesIO:
    """Генерировать карточку для шаринга"""
    return card_generator.create_share_card(
        home_team=match_data['home_team'],
        away_team=match_data['away_team'],
        home_score=match_data['home_score'],
        away_score=match_data['away_score'],
        analysis=analysis
    )