#!/bin/bash

echo "🦉🐙 OctoOwl Bot Setup & Run"
echo "=========================="
echo ""

# Проверяем наличие Python
if command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
elif command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    echo "❌ Python не найден! Установите Python 3.8+"
    exit 1
fi

echo "✅ Используем Python: $PYTHON_CMD"

# Устанавливаем минимальные зависимости напрямую
echo ""
echo "📦 Установка минимальных зависимостей..."
echo "--------------------------------------"

$PYTHON_CMD -m pip install --user python-dotenv
$PYTHON_CMD -m pip install --user aiogram
$PYTHON_CMD -m pip install --user aiohttp
$PYTHON_CMD -m pip install --user redis
$PYTHON_CMD -m pip install --user pytz

echo ""
echo "✅ Зависимости установлены!"
echo ""
echo "🚀 Запускаем бота..."
echo "===================="
echo ""

# Запускаем бота
$PYTHON_CMD bot/main.py