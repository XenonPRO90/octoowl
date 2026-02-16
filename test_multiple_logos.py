"""
Тестовый скрипт для проверки логотипов разных команд включая проблемные
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.services.html_card_generator import HTMLCardGenerator

async def test_problem_teams():
    """Тестировать логотипы проблемных команд"""

    async with HTMLCardGenerator() as generator:
        # Тестируем проблемные команды
        test_teams = [
            ("Galatasaray SK", "Galatasaray"),
            ("Juventus FC", "Juventus"),
            ("Coventry City FC", "Coventry City"),
            ("Middlesbrough FC", "Middlesbrough"),
            ("Rio Ave FC", "Rio Ave"),
            ("Moreirense FC", "Moreirense")
        ]

        print("🦉🐙 Тестирование логотипов проблемных команд...")
        print("=" * 70)

        results = []
        for original_name, expected in test_teams:
            print(f"\n🏟️ {original_name}")
            print("-" * 50)

            # Получаем логотип
            logo = await generator.get_team_logo_base64(original_name)

            if logo.startswith("data:image/png") or logo.startswith("data:image/jpeg"):
                print(f"  ✅ Логотип найден! (размер: {len(logo)} символов)")
                results.append((original_name, True))
            else:
                print(f"  ❌ Placeholder (начинается с: {logo[:30]}...)")
                results.append((original_name, False))

        print("\n" + "=" * 70)
        print("📊 Результаты:")
        print("-" * 70)

        success_count = sum(1 for _, success in results if success)
        total = len(results)

        for name, success in results:
            status = "✅" if success else "❌"
            print(f"  {status} {name}")

        print("-" * 70)
        print(f"Успешно: {success_count}/{total} ({success_count*100/total:.0f}%)")

        if success_count < total:
            print("\n⚠️ Не все логотипы найдены! Проверьте альтернативные названия.")
        else:
            print("\n✅ Все логотипы загружаются успешно!")

        return success_count == total

if __name__ == "__main__":
    all_good = asyncio.run(test_problem_teams())
    if not all_good:
        sys.exit(1)