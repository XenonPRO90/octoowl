"""
Тестовый скрипт для проверки логотипов в HTML
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.services.html_card_generator import HTMLCardGenerator

async def test_logos():
    """Тестировать загрузку и отображение логотипов"""

    async with HTMLCardGenerator() as generator:
        # Тестируем загрузку логотипов для разных команд
        teams = [
            "Real Madrid",
            "Barcelona",
            "Manchester United",
            "Liverpool",
            "Bayern Munich",
            "Juventus",
            "Paris Saint-Germain"
        ]

        print("🦉🐙 Тестирование загрузки логотипов...")
        print("-" * 50)

        for team in teams:
            print(f"Загружаю логотип для {team}...")
            logo_base64 = await generator.get_team_logo_base64(team)

            # Проверяем, что это data URL
            if logo_base64.startswith("data:image"):
                # Проверяем размер (data URL должен быть больше 100 символов для реального изображения)
                if len(logo_base64) > 1000:
                    print(f"✅ {team}: Логотип загружен (размер: {len(logo_base64)} символов)")
                else:
                    print(f"⚠️ {team}: Логотип слишком маленький или placeholder")
            else:
                print(f"❌ {team}: Неверный формат логотипа")

        print("-" * 50)

        # Теперь создадим полную карточку
        print("\nСоздаю карточку с логотипами...")

        # Получаем логотипы
        home_logo = await generator.get_team_logo_base64("Real Madrid")
        away_logo = await generator.get_team_logo_base64("Barcelona")

        # Генерируем HTML
        html = generator.generate_prediction_html(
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

        # Проверяем, что логотипы действительно вставлены в HTML
        if 'data:image' in html:
            print("✅ Логотипы вставлены в HTML")

            # Сохраняем для проверки
            with open("test_logos_card.html", "w", encoding="utf-8") as f:
                f.write(html)
            print("📝 HTML сохранен в test_logos_card.html")

            # Проверяем, есть ли реальные base64 данные
            import re
            logo_matches = re.findall(r'data:image/[^"]+', html)
            print(f"📊 Найдено {len(logo_matches)} логотипов в HTML")
            for i, match in enumerate(logo_matches, 1):
                print(f"   Логотип {i}: {match[:50]}... (размер: {len(match)} символов)")
        else:
            print("❌ Логотипы НЕ найдены в HTML!")

if __name__ == "__main__":
    print("🦉🐙 Тестирование логотипов в HTML генераторе...")
    asyncio.run(test_logos())
    print("\n✅ Тестирование завершено!")