#!/bin/bash

echo "🦉🐙 Setting up OctoOwl Bot..."

# Создаём виртуальное окружение
echo "📦 Creating virtual environment..."
python3 -m venv venv || python -m venv venv

# Активируем виртуальное окружение
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Обновляем pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Устанавливаем зависимости
echo "📚 Installing dependencies..."
pip install -r requirements.txt

# Запускаем Docker контейнеры
echo "🐳 Starting Docker containers..."
docker-compose up -d

# Ждём пока контейнеры запустятся
echo "⏳ Waiting for containers to start..."
sleep 5

# Проверяем статус контейнеров
docker-compose ps

echo "✅ Setup complete!"
echo ""
echo "To start the bot, run:"
echo "  source venv/bin/activate"
echo "  python bot/main.py"
echo ""
echo "Or use the run script:"
echo "  ./run.sh"