"""
Тестовый скрипт для проверки API логотипов
"""

import asyncio
import aiohttp
import ssl
import certifi

async def test_api():
    """Проверить, что возвращает API"""

    ssl_context = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(ssl=ssl_context)

    async with aiohttp.ClientSession(connector=connector) as session:
        url = "https://www.thesportsdb.com/api/v1/json/3/searchteams.php"

        teams = ["Real Madrid", "Barcelona", "Manchester United"]

        for team in teams:
            print(f"\nЗапрос для {team}...")
            print(f"URL: {url}?t={team}")

            try:
                async with session.get(url, params={"t": team}) as response:
                    print(f"Статус: {response.status}")
                    if response.status == 200:
                        data = await response.json()

                        if data and 'teams' in data and data['teams']:
                            team_data = data['teams'][0]
                            print(f"Найдена команда: {team_data.get('strTeam', 'unknown')}")

                            # Проверяем поле с логотипом
                            badge_url = team_data.get('strBadge', '') or team_data.get('strTeamBadge', '')
                            if badge_url:
                                print(f"✅ URL логотипа: {badge_url}")
                            else:
                                print(f"❌ Логотип не найден")
                                print(f"Доступные поля: {list(team_data.keys())[:10]}")
                        else:
                            print(f"❌ Команда не найдена в API")
                            print(f"Ответ: {data}")
                    else:
                        print(f"❌ Ошибка API: {response.status}")
            except Exception as e:
                print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    print("🦉🐙 Тестирование API TheSportsDB...")
    asyncio.run(test_api())
    print("\n✅ Тест завершен!")