# 🔄 Инструкция по перезапуску бота

Если бот не отвечает, нужно перезапустить его. Проблема в том, что запущено несколько экземпляров одновременно.

## Как перезапустить бота:

### 1. Откройте Activity Monitor (Мониторинг системы) на Mac
- Нажмите Cmd + Space
- Введите "Activity Monitor"
- Откройте приложение

### 2. Найдите процессы Python
- В поиске введите "Python"
- Найдите все процессы Python или python3

### 3. Завершите все процессы Python
- Выделите каждый процесс Python
- Нажмите кнопку X (Force Quit)
- Подтвердите завершение

### 4. Запустите бота заново
В терминале в папке проекта выполните:

```bash
cd /Users/romanpisulov/Desktop/octoowl
./venv/bin/python -m bot.main
```

### Альтернативный способ (через терминал):

1. Откройте новый терминал
2. Выполните команды:

```bash
# Остановить все процессы Python
killall Python python python3

# Подождать 3 секунды
sleep 3

# Перейти в папку проекта
cd /Users/romanpisulov/Desktop/octoowl

# Запустить бота
./venv/bin/python -m bot.main
```

## ✅ Как проверить что бот работает:

1. В терминале должно появиться:
```
🦉🐙 Starting OctoOwl bot...
✅ Live predictions router loaded
🚀 Bot is running!
Run polling for bot @OctoOwlBot
```

2. Откройте Telegram
3. Найдите @OctoOwlBot
4. Отправьте /start или /predict
5. Бот должен ответить

## ⚠️ Важно:
- Должен быть запущен ТОЛЬКО ОДИН экземпляр бота
- Если видите ошибку "Conflict: terminated by other getUpdates request" - значит запущено несколько ботов