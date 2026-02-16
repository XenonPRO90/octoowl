"""
Тестовый скрипт для проверки загрузки логотипов с разными вариантами названий
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.services.html_card_generator import HTMLCardGenerator

async def test_team_variants():
    """Тестировать загрузку логотипов для разных вариантов названий"""

    async with HTMLCardGenerator() as generator:
        # Тестируем разные варианты названий
        test_teams = [
            ("Real Madrid", "Real"),
            ("Barcelona", "Barca"),
            ("Manchester United", "Man United"),
            ("Manchester City", "Man City"),
            ("Bayern Munich", "Bayern"),
            ("Paris Saint-Germain", "PSG"),
            ("Atletico Madrid", "Atletico"),
            ("Inter Milan", "Inter"),
            ("AC Milan", "Milan"),
            ("AS Roma", "Roma"),
            ("SSC Napoli", "Napoli"),
            ("Tottenham", "Spurs")
        ]

        print("🦉🐙 Тестирование загрузки логотипов для разных вариантов названий...")
        print("=" * 70)

        for full_name, short_name in test_teams:
            print(f"\nТестирую: {full_name} / {short_name}")
            print("-" * 50)

            # Тестируем полное название
            logo_full = await generator.get_team_logo_base64(full_name)
            if logo_full.startswith("data:image/png") or logo_full.startswith("data:image/jpeg"):
                print(f"✅ {full_name}: Логотип найден ({len(logo_full)} символов)")
            else:
                print(f"⚠️ {full_name}: Placeholder")

            # Тестируем короткое название
            logo_short = await generator.get_team_logo_base64(short_name)
            if logo_short.startswith("data:image/png") or logo_short.startswith("data:image/jpeg"):
                print(f"✅ {short_name}: Логотип найден ({len(logo_short)} символов)")
            else:
                print(f"⚠️ {short_name}: Placeholder")

            # Проверяем, одинаковые ли логотипы
            if logo_full.startswith("data:image") and logo_short.startswith("data:image"):
                if logo_full == logo_short:
                    print("🎯 Оба варианта дают одинаковый логотип")
                else:
                    print("⚠️ Разные логотипы для разных вариантов названий")

if __name__ == "__main__":
    print("🦉🐙 Тестирование вариантов названий команд...")
    asyncio.run(test_team_variants())
    print("\n✅ Тестирование завершено!")