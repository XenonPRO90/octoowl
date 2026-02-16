#!/usr/bin/env python3
"""
Тестирование генерации карточек
"""

from bot.services.image_generator import (
    generate_welcome_card,
    generate_prediction_card,
    generate_share_card
)

def test_cards():
    """Тестируем генерацию всех типов карточек"""

    print("🎨 Тестируем генерацию карточек...")

    # 1. Карточка приветствия
    print("\n1. Создаем карточку приветствия...")
    welcome = generate_welcome_card("Роман", 42)
    with open("test_welcome.png", "wb") as f:
        f.write(welcome.read())
    print("✅ Сохранено в test_welcome.png")

    # 2. Карточка прогноза
    print("\n2. Создаем карточку прогноза...")
    prediction_data = {
        'home_team': 'AVS',
        'away_team': 'Sporting Clube de Braga',
        'home_score': 2,
        'away_score': 1,
        'home_prob': 0.416,
        'draw_prob': 0.350,
        'away_prob': 0.234,
        'confidence': 0.6,
        'competition': 'Primeira Liga'
    }
    prediction = generate_prediction_card(prediction_data)
    with open("test_prediction.png", "wb") as f:
        f.write(prediction.read())
    print("✅ Сохранено в test_prediction.png")

    # 3. Карточка для шаринга
    print("\n3. Создаем карточку для шаринга...")
    share_data = {
        'home_team': 'Real Madrid',
        'away_team': 'Barcelona',
        'home_score': 3,
        'away_score': 1
    }
    analysis = {
        'Форма': 'Отличная, 5 побед подряд',
        'Дома/В гостях': 'Дома +15 Elo рейтинг',
        'Мотивация': 'Борьба за титул',
        'История встреч': '3 победы в последних 5'
    }
    share = generate_share_card(share_data, analysis)
    with open("test_share.png", "wb") as f:
        f.write(share.read())
    print("✅ Сохранено в test_share.png")

    print("\n✨ Все карточки успешно созданы!")
    print("Проверьте файлы: test_welcome.png, test_prediction.png, test_share.png")


if __name__ == "__main__":
    test_cards()