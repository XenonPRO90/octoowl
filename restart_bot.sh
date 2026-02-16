#!/bin/bash

echo "🛑 Останавливаем все экземпляры бота..."

# Убиваем все процессы Python с bot.main
killall Python python python3 2>/dev/null || true

# Ждем немного
sleep 3

echo "🚀 Запускаем бота..."
# Запускаем бота
./venv/bin/python -m bot.main