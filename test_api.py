#!/usr/bin/env python3
"""
Тестирование Football-Data.org API
"""

import asyncio
import os
from datetime import datetime
from bot.services.football_api import FootballAPI

async def test_api():
    """Тестируем API с реальным ключом"""

    print("🦉🐙 Тестируем Football-Data.org API")
    print("=" * 40)

    # API ключ из окружения
    api_key = os.getenv('FOOTBALL_DATA_API_KEY', '87889d70029d451a93fa4a9a8b3227cc')
    print(f"✅ API ключ: {api_key[:10]}...")
    print()

    async with FootballAPI(api_key) as api:
        # Получаем матчи на сегодня
        print("📅 Получаем матчи на сегодня...")
        today_matches = await api.get_today_matches()

        if today_matches:
            print(f"✅ Найдено {len(today_matches)} матчей на сегодня:")
            for match in today_matches[:5]:  # Показываем первые 5
                time = match.kickoff_time.strftime("%H:%M")
                print(f"  ⚽ {time} - {match.home_team} vs {match.away_team}")
                print(f"     🏆 {match.competition}")
        else:
            print("❌ Нет матчей на сегодня")

        print()

        # Получаем предстоящие матчи
        print("📅 Получаем предстоящие матчи (7 дней)...")
        upcoming = await api.get_upcoming_matches(days=7)

        if upcoming:
            print(f"✅ Найдено {len(upcoming)} предстоящих матчей:")
            for match in upcoming[:5]:  # Показываем первые 5
                date = match.kickoff_time.strftime("%d.%m %H:%M")
                print(f"  ⚽ {date} - {match.home_team} vs {match.away_team}")
                print(f"     🏆 {match.competition}")
        else:
            print("❌ Нет предстоящих матчей")

    print()
    print("✅ Тест завершен успешно!")


if __name__ == "__main__":
    # Загружаем переменные окружения
    from dotenv import load_dotenv
    load_dotenv()

    # Запускаем тест
    asyncio.run(test_api())