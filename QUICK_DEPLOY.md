# OctoOwl - Быстрый деплой

Краткая инструкция для быстрого развертывания бота на продакшн сервере.

## Метод 1: Docker (Рекомендуется)

### Автоматический деплой

```bash
# Скачайте скрипт деплоя
curl -fsSL https://raw.githubusercontent.com/yourusername/octoowl/main/deploy.sh -o deploy.sh

# Запустите автоматический деплой
sudo bash deploy.sh docker
```

### Ручной деплой

```bash
# 1. Установите Docker
curl -fsSL https://get.docker.com | sh

# 2. Клонируйте репозиторий
git clone https://github.com/yourusername/octoowl.git
cd octoowl

# 3. Настройте окружение
cp .env.production.example .env
nano .env  # Заполните TELEGRAM_BOT_TOKEN и другие параметры

# 4. Запустите
docker-compose -f docker-compose.production.yml up -d

# 5. Проверьте
docker-compose -f docker-compose.production.yml ps
docker-compose -f docker-compose.production.yml logs -f bot
```

## Метод 2: systemd

### Автоматический деплой

```bash
sudo bash deploy.sh systemd
```

### Ручной деплой

```bash
# 1. Подготовка
sudo apt update && sudo apt install -y python3 python3-pip python3-venv git

# 2. Создание пользователя и директории
sudo useradd -r -s /bin/bash -d /opt/octoowl octoowl
sudo git clone https://github.com/yourusername/octoowl.git /opt/octoowl

# 3. Настройка Python окружения
cd /opt/octoowl
sudo -u octoowl python3 -m venv venv
sudo -u octoowl venv/bin/pip install -r requirements-production.txt

# 4. Конфигурация
sudo cp .env.production.example .env
sudo nano .env  # Заполните параметры
sudo chown octoowl:octoowl .env
sudo chmod 600 .env

# 5. Установка сервиса
sudo cp octoowl.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable octoowl
sudo systemctl start octoowl

# 6. Проверка
sudo systemctl status octoowl
sudo journalctl -u octoowl -f
```

## Обязательные настройки в .env

```bash
# Минимальная конфигурация
TELEGRAM_BOT_TOKEN=your_bot_token_here
POSTGRES_PASSWORD=strong_password
REDIS_PASSWORD=strong_password
API_KEY=random_secure_key
```

## Проверка работоспособности

```bash
# Проверка здоровья
curl http://localhost:8080/health

# Проверка метрик
curl http://localhost:9090/metrics

# Проверка бота
# Отправьте /start вашему боту в Telegram
```

## Управление

### Docker

```bash
# Просмотр логов
docker-compose -f docker-compose.production.yml logs -f bot

# Перезапуск
docker-compose -f docker-compose.production.yml restart bot

# Остановка
docker-compose -f docker-compose.production.yml down

# Обновление
git pull
docker-compose -f docker-compose.production.yml build
docker-compose -f docker-compose.production.yml up -d
```

### systemd

```bash
# Просмотр логов
sudo journalctl -u octoowl -f

# Перезапуск
sudo systemctl restart octoowl

# Остановка
sudo systemctl stop octoowl

# Обновление
cd /opt/octoowl
sudo -u octoowl git pull
sudo -u octoowl venv/bin/pip install -r requirements-production.txt
sudo systemctl restart octoowl
```

## Management API

```bash
# Health Check
curl http://localhost:8080/health

# Перезапуск через API (требует API_KEY)
curl -X POST http://localhost:8080/restart \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"method": "docker"}'

# Обновление через API
curl -X POST http://localhost:8080/update \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Автономные агенты

Бот включает следующие автономные компоненты:

- **Health Check** - Мониторинг здоровья (порт 8080)
- **Auto-Updater** - Автоматические обновления из Git
- **Error Handler** - Обработка ошибок с уведомлениями
- **API Server** - REST API для управления
- **Prometheus Exporter** - Метрики для мониторинга (порт 9090)

Все компоненты настраиваются через переменные окружения в `.env`.

## Полная документация

Смотрите [README_DEPLOY.md](./README_DEPLOY.md) для подробной информации.

## Поддержка

- Issues: https://github.com/yourusername/octoowl/issues
- Telegram: @yourusername
