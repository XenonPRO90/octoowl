"""
Тестовый скрипт для проверки HTML генератора карточек
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.services.html_card_generator import HTMLCardGenerator

async def test_prediction_card():
    """Тестировать генерацию карточки прогноза"""

    async with HTMLCardGenerator() as generator:
        # Тестовые данные
        # Сначала получаем логотипы команд
        home_logo = await generator.get_team_logo_base64("Real Madrid")
        away_logo = await generator.get_team_logo_base64("Barcelona")

        result = generator.generate_prediction_html(
            home_team="Real Madrid",
            away_team="Barcelona",
            home_score=2,
            away_score=1,
            home_prob=0.55,
            draw_prob=0.25,
            away_prob=0.20,
            confidence=0.75,
            competition="La Liga",
            home_logo=home_logo,
            away_logo=away_logo
        )

        if result:
            print(f"✅ HTML карточки создан")
            # Сохраняем HTML в файл для просмотра
            with open("test_card.html", "w", encoding="utf-8") as f:
                f.write(result)
            print(f"📝 HTML сохранен в test_card.html")
        else:
            print("❌ Ошибка создания HTML карточки")

if __name__ == "__main__":
    print("🦉🐙 Тестирование HTML генератора карточек...")
    asyncio.run(test_prediction_card())
    print("✅ Тестирование завершено!")