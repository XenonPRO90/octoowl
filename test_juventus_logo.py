"""
Тест для поиска правильного названия Juventus в API
"""

import asyncio
import aiohttp
import ssl
import certifi
import json

async def test_juventus_variants():
    """Проверить разные варианты названия Juventus"""

    ssl_context = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(ssl=ssl_context)

    async with aiohttp.ClientSession(connector=connector) as session:
        # Варианты названий для проверки
        variants = [
            "Juventus",
            "Juventus FC",
            "Juventus Turin",
            "Juve",
            "Juventus Football Club",
            "FC Juventus"
        ]

        print("🦉🐙 Поиск логотипа Juventus в API...")
        print("=" * 60)

        for variant in variants:
            print(f"\nПроверяю: '{variant}'")
            url = "https://www.thesportsdb.com/api/v1/json/3/searchteams.php"
            params = {"t": variant}

            try:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        teams = data.get("teams", [])

                        if teams and len(teams) > 0:
                            team = teams[0]
                            team_name = team.get('strTeam', 'Unknown')
                            badge_url = team.get('strBadge', '') or team.get('strTeamBadge', '')

                            if badge_url:
                                print(f"  ✅ НАЙДЕНО!")
                                print(f"  Название в API: {team_name}")
                                print(f"  URL логотипа: {badge_url[:80]}...")
                                print(f"  ID команды: {team.get('idTeam', 'N/A')}")

                                # Показываем все доступные поля с логотипами
                                logo_fields = ['strBadge', 'strTeamBadge', 'strLogo', 'strTeamLogo']
                                for field in logo_fields:
                                    if team.get(field):
                                        print(f"  {field}: есть")
                                return team_name  # Возвращаем правильное название
                            else:
                                print(f"  ❌ Команда найдена, но нет логотипа")
                        else:
                            print(f"  ❌ Не найдено")
                    else:
                        print(f"  ❌ HTTP {response.status}")

            except Exception as e:
                print(f"  ❌ Ошибка: {e}")

        print("\n" + "=" * 60)
        print("❌ Juventus не найден ни в одном варианте!")
        return None

if __name__ == "__main__":
    correct_name = asyncio.run(test_juventus_variants())
    if correct_name:
        print(f"\n✅ Используйте название: '{correct_name}' для поиска в API")