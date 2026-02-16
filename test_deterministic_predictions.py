"""
Тестовый скрипт для проверки детерминированности предсказаний
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bot.services.prediction_model import PredictionModel

def test_deterministic_predictions():
    """Проверить, что предсказания детерминированы"""

    model = PredictionModel()

    # Тестируем несколько матчей
    test_matches = [
        ("Real Madrid", "Barcelona", "2024-02-16"),
        ("Manchester United", "Liverpool", "2024-02-16"),
        ("Bayern Munich", "Borussia Dortmund", "2024-02-17"),
        ("Milan", "Inter", None)  # Без даты
    ]

    print("🦉🐙 Тестирование детерминированности предсказаний...")
    print("=" * 70)

    for home, away, date in test_matches:
        print(f"\n🏟️ Матч: {home} vs {away}")
        if date:
            print(f"📅 Дата: {date}")
        print("-" * 50)

        # Генерируем несколько предсказаний подряд
        predictions = []
        for i in range(5):
            pred = model.predict_match(home, away, match_date=date)
            predictions.append(pred)
            print(f"  Попытка {i+1}: {pred.predicted_score[0]}:{pred.predicted_score[1]} " +
                  f"(H:{pred.home_win:.1%} D:{pred.draw:.1%} A:{pred.away_win:.1%})")

        # Проверяем, что все предсказания одинаковые
        first_score = predictions[0].predicted_score
        all_same = all(p.predicted_score == first_score for p in predictions)

        if all_same:
            print(f"✅ Предсказания стабильны! Всегда {first_score[0]}:{first_score[1]}")
        else:
            print(f"❌ ОШИБКА: Предсказания различаются!")
            unique_scores = set(p.predicted_score for p in predictions)
            print(f"   Найдены разные счета: {unique_scores}")

    print("\n" + "=" * 70)

    # Проверяем, что для разных дат - разные предсказания
    print("\n📅 Проверка зависимости от даты:")
    print("-" * 50)

    home, away = "Real Madrid", "Barcelona"
    pred1 = model.predict_match(home, away, match_date="2024-02-16")
    pred2 = model.predict_match(home, away, match_date="2024-02-17")
    pred3 = model.predict_match(home, away, match_date="2024-02-16")  # Та же дата что и pred1

    print(f"16.02.2024: {pred1.predicted_score[0]}:{pred1.predicted_score[1]}")
    print(f"17.02.2024: {pred2.predicted_score[0]}:{pred2.predicted_score[1]}")
    print(f"16.02.2024 (повтор): {pred3.predicted_score[0]}:{pred3.predicted_score[1]}")

    if pred1.predicted_score == pred3.predicted_score:
        print("✅ Для одинаковых дат - одинаковые предсказания")
    else:
        print("❌ ОШИБКА: Разные предсказания для одной даты!")

    # Может быть одинаково или разное для разных дат - это нормально
    if pred1.predicted_score != pred2.predicted_score:
        print("✅ Для разных дат могут быть разные предсказания")
    else:
        print("ℹ️ Для разных дат получились одинаковые предсказания (это нормально)")

if __name__ == "__main__":
    test_deterministic_predictions()
    print("\n✅ Тестирование завершено!")