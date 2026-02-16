#!/bin/bash

echo "🦉🐙 OctoOwl Bot Launcher"
echo "========================"
echo ""

# Проверяем наличие виртуальной среды
if [ ! -d "venv" ]; then
    echo "⚠️  Virtual environment not found. Creating one..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Активируем виртуальную среду
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Проверяем наличие .env файла
if [ ! -f ".env" ]; then
    echo "❌ .env file not found!"
    echo "Please create .env file with TELEGRAM_BOT_TOKEN"
    exit 1
fi

# Проверяем установку зависимостей
echo "📦 Checking dependencies..."
python -m pip list | grep aiogram > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Installing dependencies..."
    pip install -r requirements-simple.txt
fi

echo ""
echo "🚀 Starting OctoOwl bot..."
echo "========================"
echo "Press Ctrl+C to stop"
echo ""

# Запускаем бота с правильным путем модулей
python -m bot.main