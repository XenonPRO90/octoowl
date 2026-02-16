#!/usr/bin/env python3
"""
Скрипт для остановки всех экземпляров бота и запуска одного нового
"""

import os
import signal
import subprocess
import time
import psutil

def kill_bot_processes():
    """Убить все процессы бота"""
    killed_count = 0

    # Ищем все процессы Python
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            # Проверяем, что это Python процесс с bot.main
            if proc.info['name'] and 'python' in proc.info['name'].lower():
                cmdline = proc.info.get('cmdline', [])
                if cmdline and any('bot.main' in arg for arg in cmdline):
                    print(f"Убиваем процесс PID: {proc.info['pid']}")
                    os.kill(proc.info['pid'], signal.SIGTERM)
                    killed_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    return killed_count

def main():
    print("🛑 Останавливаем все экземпляры бота...")

    # Убиваем процессы
    killed = kill_bot_processes()

    if killed > 0:
        print(f"✅ Остановлено {killed} процессов")
        print("⏳ Ждем 3 секунды...")
        time.sleep(3)
    else:
        print("ℹ️ Активных процессов не найдено")

    print("🚀 Запускаем бота...")

    # Запускаем новый экземпляр
    subprocess.run(["./venv/bin/python", "-m", "bot.main"])

if __name__ == "__main__":
    main()