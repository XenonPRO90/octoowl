#!/bin/bash

echo "🦉🐙 OctoOwl Database Setup"
echo "=========================="
echo ""

# Проверяем Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker не установлен!"
    echo "Установите Docker Desktop с https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "✅ Docker найден"
echo ""

# Запускаем контейнеры
echo "🐳 Запускаем PostgreSQL и Redis..."
docker-compose up -d

# Ждем запуска PostgreSQL
echo "⏳ Ожидаем запуск PostgreSQL..."
sleep 5

# Проверяем доступность PostgreSQL
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    docker-compose exec -T postgres pg_isready -U octoowl > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "✅ PostgreSQL готов!"
        break
    fi
    attempt=$((attempt + 1))
    echo "   Попытка $attempt из $max_attempts..."
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo "❌ PostgreSQL не запустился"
    exit 1
fi

# Активируем виртуальное окружение
echo ""
echo "🔧 Активируем Python окружение..."
source venv/bin/activate

# Устанавливаем зависимости для БД
echo "📦 Устанавливаем зависимости БД..."
pip install -q sqlalchemy alembic asyncpg psycopg2-binary

# Инициализируем Alembic
echo ""
echo "🔄 Создаем миграции..."
if [ ! -d "migrations/versions" ]; then
    mkdir -p migrations/versions
fi

# Создаем первую миграцию
alembic revision --autogenerate -m "Initial migration" 2>/dev/null || true

# Применяем миграции
echo "📝 Применяем миграции к БД..."
alembic upgrade head

echo ""
echo "✅ База данных готова!"
echo ""
echo "📊 Информация о подключении:"
echo "   PostgreSQL: postgresql://octoowl:octoowl_password@localhost:5432/octoowl"
echo "   Redis: redis://localhost:6379"
echo "   Adminer: http://localhost:8080"
echo ""
echo "🚀 Теперь можно запускать бота: ./run.sh"