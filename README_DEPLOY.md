# OctoOwl - Руководство по развертыванию

Полное руководство по развертыванию Telegram-бота OctoOwl на продакшн сервере с автономным управлением.

## Содержание

- [Требования к серверу](#требования-к-серверу)
- [Методы развертывания](#методы-развертывания)
- [Быстрый старт с Docker](#быстрый-старт-с-docker)
- [Развертывание с systemd](#развертывание-с-systemd)
- [Автоматический деплой](#автоматический-деплой)
- [Система управления](#система-управления)
- [Мониторинг](#мониторинг)
- [Обслуживание](#обслуживание)
- [Устранение неполадок](#устранение-неполадок)

---

## Требования к серверу

### Минимальные требования
- **OS**: Ubuntu 20.04+ / Debian 11+ / CentOS 8+
- **CPU**: 1 vCPU (рекомендуется 2+)
- **RAM**: 512 MB (рекомендуется 2GB+)
- **Disk**: 5 GB свободного места
- **Network**: Стабильное интернет-соединение

### Рекомендуемые требования
- **OS**: Ubuntu 22.04 LTS
- **CPU**: 2 vCPU
- **RAM**: 2 GB
- **Disk**: 20 GB SSD
- **Network**: 100 Mbps+

### Необходимое ПО
- Python 3.11+
- Docker & Docker Compose (для Docker-развертывания)
- Git
- PostgreSQL 16 (опционально, если не используется Docker)
- Redis 7 (опционально, если не используется Docker)

---

## Методы развертывания

OctoOwl поддерживает три метода развертывания:

1. **Docker Compose** (рекомендуется) - Полная изоляция, легкое обновление
2. **systemd** - Нативное выполнение, меньше overhead
3. **Ручная установка** - Максимальный контроль

---

## Быстрый старт с Docker

### 1. Подготовка сервера

```bash
# Обновите систему
sudo apt update && sudo apt upgrade -y

# Установите Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Установите Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Перезайдите в систему для применения прав
exit
```

### 2. Клонирование репозитория

```bash
# Клонируйте репозиторий
git clone https://github.com/yourusername/octoowl.git
cd octoowl

# Или используйте автоматический скрипт деплоя
sudo bash deploy.sh docker
```

### 3. Настройка окружения

```bash
# Скопируйте пример конфигурации
cp .env.production.example .env

# Отредактируйте конфигурацию
nano .env
```

**Обязательные параметры:**
- `TELEGRAM_BOT_TOKEN` - токен от @BotFather
- `POSTGRES_PASSWORD` - пароль для PostgreSQL
- `REDIS_PASSWORD` - пароль для Redis
- `API_KEY` - ключ для Management API

### 4. Запуск

```bash
# Запустите все сервисы
docker-compose -f docker-compose.production.yml up -d

# Проверьте статус
docker-compose -f docker-compose.production.yml ps

# Просмотрите логи
docker-compose -f docker-compose.production.yml logs -f bot
```

### 5. Проверка работоспособности

```bash
# Проверьте health endpoint
curl http://localhost:8080/health

# Проверьте метрики
curl http://localhost:9090/metrics

# Проверьте бота в Telegram
# Отправьте /start вашему боту
```

---

## Развертывание с systemd

### 1. Автоматическая установка

```bash
# Скачайте и запустите скрипт деплоя
sudo bash deploy.sh systemd
```

### 2. Ручная установка

```bash
# Создайте пользователя
sudo useradd -r -s /bin/bash -d /opt/octoowl octoowl

# Клонируйте репозиторий
sudo git clone https://github.com/yourusername/octoowl.git /opt/octoowl
cd /opt/octoowl

# Создайте виртуальное окружение
sudo -u octoowl python3 -m venv venv
sudo -u octoowl venv/bin/pip install -r requirements.txt

# Настройте окружение
sudo cp .env.production.example .env
sudo nano .env
sudo chown octoowl:octoowl .env
sudo chmod 600 .env

# Создайте необходимые директории
sudo mkdir -p logs cache data backups
sudo chown -R octoowl:octoowl logs cache data backups

# Установите systemd service
sudo cp octoowl.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable octoowl
sudo systemctl start octoowl
```

### 3. Управление сервисом

```bash
# Проверить статус
sudo systemctl status octoowl

# Просмотреть логи
sudo journalctl -u octoowl -f

# Перезапустить
sudo systemctl restart octoowl

# Остановить
sudo systemctl stop octoowl
```

---

## Автоматический деплой

Скрипт `deploy.sh` автоматизирует весь процесс развертывания.

### Использование

```bash
# Docker развертывание
sudo ./deploy.sh docker

# systemd развертывание
sudo ./deploy.sh systemd
```

### Что делает скрипт

1. Проверяет системные требования
2. Устанавливает зависимости
3. Создает пользователя и директории
4. Клонирует репозиторий
5. Настраивает виртуальное окружение
6. Запускает сервисы
7. Настраивает автоматические бэкапы
8. Конфигурирует ротацию логов

---

## Система управления

OctoOwl включает встроенную систему автономного управления.

### Management API

API для управления ботом доступен на порту 8080.

#### Endpoints

```bash
# Health Check
curl http://localhost:8080/health

# Статус бота
curl http://localhost:8080/status

# Перезапуск бота (требует API_KEY)
curl -X POST http://localhost:8080/restart \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"method": "docker"}'

# Обновление бота (требует API_KEY)
curl -X POST http://localhost:8080/update \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"method": "docker"}'
```

### Health Check

Проверка здоровья бота вручную:

```bash
# С использованием Python модуля
python -m bot.management.health_check

# Или через Docker
docker-compose -f docker-compose.production.yml exec bot \
  python -m bot.management.health_check
```

### Auto-Updater

Автоматическое обновление из Git репозитория.

**Конфигурация в .env:**
```bash
AUTO_RESTART=true
GIT_BRANCH=main
UPDATE_INTERVAL=3600  # Проверка каждый час
```

**Ручная проверка обновлений:**
```bash
python -m bot.management.auto_updater
```

### Error Handler

Автоматическая обработка ошибок с уведомлениями.

**Конфигурация в .env:**
```bash
ERROR_WEBHOOK_URL=https://your-webhook-url.com/errors
ADMIN_CHAT_ID=your_telegram_id
```

---

## Мониторинг

### Prometheus Metrics

Метрики доступны на порту 9090 в формате Prometheus.

```bash
# Просмотр метрик
curl http://localhost:9090/metrics
```

### Доступные метрики

- `octoowl_uptime_seconds` - время работы бота
- `octoowl_health_status` - статус здоровья (1=healthy, 0=unhealthy)
- `octoowl_requests_total` - общее количество запросов
- `octoowl_errors_total` - общее количество ошибок
- `octoowl_system_cpu_percent` - использование CPU
- `octoowl_system_memory_percent` - использование памяти
- `octoowl_database_status` - статус подключения к БД
- `octoowl_redis_status` - статус подключения к Redis

### Настройка Prometheus

1. Установите Prometheus:
```bash
docker run -d \
  --name prometheus \
  -p 9091:9090 \
  -v ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml \
  prom/prometheus
```

2. Создайте `monitoring/prometheus.yml`:
```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'octoowl'
    static_configs:
      - targets: ['localhost:9090']
```

### Алерты

Правила алертов находятся в `monitoring/alerts.yml`.

Основные алерты:
- Бот недоступен более 2 минут
- Высокое использование CPU/памяти
- Ошибки подключения к БД/Redis
- Высокая частота ошибок

---

## Обслуживание

### Логи

**Docker:**
```bash
# Просмотр логов всех сервисов
docker-compose -f docker-compose.production.yml logs -f

# Логи конкретного сервиса
docker-compose -f docker-compose.production.yml logs -f bot
```

**systemd:**
```bash
# Просмотр логов
journalctl -u octoowl -f

# Логи за последний час
journalctl -u octoowl --since "1 hour ago"

# Логи с ошибками
journalctl -u octoowl -p err
```

**Файловые логи:**
```bash
tail -f logs/bot.log
tail -f logs/api_server.log
tail -f logs/auto_updater.log
```

### Бэкапы

Автоматические бэкапы настраиваются скриптом деплоя.

**Ручной бэкап:**
```bash
# Бэкап базы данных
docker-compose -f docker-compose.production.yml exec postgres \
  pg_dump -U octoowl octoowl > backups/db_$(date +%Y%m%d_%H%M%S).sql

# Бэкап данных
tar -czf backups/data_$(date +%Y%m%d_%H%M%S).tar.gz data/

# Бэкап логов
tar -czf backups/logs_$(date +%Y%m%d_%H%M%S).tar.gz logs/
```

**Восстановление:**
```bash
# Восстановление БД
docker-compose -f docker-compose.production.yml exec -T postgres \
  psql -U octoowl octoowl < backups/db_20240101_120000.sql

# Восстановление данных
tar -xzf backups/data_20240101_120000.tar.gz
```

### Обновление

**Docker:**
```bash
# Получите последние изменения
git pull origin main

# Пересоберите образы
docker-compose -f docker-compose.production.yml build

# Перезапустите сервисы
docker-compose -f docker-compose.production.yml up -d
```

**systemd:**
```bash
# Остановите сервис
sudo systemctl stop octoowl

# Обновите код
cd /opt/octoowl
sudo -u octoowl git pull origin main

# Обновите зависимости
sudo -u octoowl venv/bin/pip install -r requirements.txt

# Запустите сервис
sudo systemctl start octoowl
```

### Ротация логов

Настроена автоматически скриптом деплоя в `/etc/logrotate.d/octoowl`.

**Ручная ротация:**
```bash
sudo logrotate -f /etc/logrotate.d/octoowl
```

---

## Устранение неполадок

### Бот не запускается

1. **Проверьте логи:**
```bash
# Docker
docker-compose -f docker-compose.production.yml logs bot

# systemd
journalctl -u octoowl -n 50
```

2. **Проверьте конфигурацию:**
```bash
# Убедитесь, что .env файл настроен правильно
cat .env | grep TELEGRAM_BOT_TOKEN
```

3. **Проверьте токен бота:**
```bash
curl https://api.telegram.org/bot<YOUR_TOKEN>/getMe
```

### Проблемы с базой данных

```bash
# Проверьте статус PostgreSQL
docker-compose -f docker-compose.production.yml ps postgres

# Проверьте логи PostgreSQL
docker-compose -f docker-compose.production.yml logs postgres

# Проверьте подключение
docker-compose -f docker-compose.production.yml exec postgres \
  psql -U octoowl -d octoowl -c "SELECT 1;"
```

### Проблемы с Redis

```bash
# Проверьте статус Redis
docker-compose -f docker-compose.production.yml ps redis

# Проверьте подключение
docker-compose -f docker-compose.production.yml exec redis \
  redis-cli ping
```

### Высокое использование ресурсов

```bash
# Проверьте использование ресурсов контейнерами
docker stats

# Проверьте логи на ошибки
docker-compose -f docker-compose.production.yml logs bot | grep ERROR

# Перезапустите сервисы
docker-compose -f docker-compose.production.yml restart
```

### Бот не отвечает на команды

1. Проверьте, что бот запущен и здоров
2. Проверьте подключение к Telegram API
3. Проверьте логи на ошибки
4. Убедитесь, что нет блокировки firewall

---

## Безопасность

### Рекомендации

1. **Используйте сильные пароли** для БД, Redis, API
2. **Ограничьте доступ** к портам через firewall
3. **Обновляйте систему** регулярно
4. **Используйте HTTPS** для Management API
5. **Настройте мониторинг** и алерты
6. **Делайте регулярные бэкапы**
7. **Не коммитьте** .env файлы в git

### Firewall

```bash
# Разрешите только необходимые порты
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 8080/tcp  # Management API (опционально)
sudo ufw allow 9090/tcp  # Metrics (опционально)
sudo ufw enable
```

---

## Поддержка

- **Issues**: https://github.com/yourusername/octoowl/issues
- **Telegram**: @yourusername
- **Email**: support@octoowl.com

---

## Лицензия

MIT License - см. файл LICENSE

---

Дата обновления: 2024-01-01
Версия: 1.0.0
