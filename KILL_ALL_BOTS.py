#!/usr/bin/env python3
"""
АГРЕССИВНЫЙ СКРИПТ ДЛЯ ОСТАНОВКИ ВСЕХ БОТОВ
"""

import os
import signal
import subprocess
import time
import psutil

def kill_all_python_processes():
    """Убить ВСЕ процессы Python"""
    killed_count = 0

    print("🔪 УБИВАЕМ ВСЕ ПРОЦЕССЫ PYTHON...")

    # Ищем ВСЕ процессы Python
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            # Проверяем, что это Python процесс
            if proc.info['name'] and 'python' in proc.info['name'].lower():
                print(f"   ☠️  Убиваем PID: {proc.info['pid']}")
                try:
                    os.kill(proc.info['pid'], signal.SIGKILL)  # SIGKILL вместо SIGTERM
                    killed_count += 1
                except:
                    pass
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

    return killed_count

def main():
    print("=" * 50)
    print("💀 ПОЛНАЯ ОСТАНОВКА ВСЕХ БОТОВ")
    print("=" * 50)

    # Убиваем ВСЕ процессы Python
    killed = kill_all_python_processes()

    print(f"\n✅ Убито {killed} процессов Python")
    print("⏳ Ждем 5 секунд для полной очистки...")
    time.sleep(5)

    print("\n🚀 Теперь можно запустить бота заново:")
    print("   ./venv/bin/python -m bot.main")
    print("\n" + "=" * 50)

if __name__ == "__main__":
    main()