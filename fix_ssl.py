#!/usr/bin/env python3
"""
Исправление SSL сертификатов для macOS
"""

import ssl
import certifi
import os

def fix_ssl_certificates():
    """Устанавливаем правильные SSL сертификаты"""

    print("🔧 Исправляем SSL сертификаты для macOS...")

    # Путь к сертификатам
    cert_path = certifi.where()
    print(f"📍 Путь к сертификатам: {cert_path}")

    # Устанавливаем переменную окружения
    os.environ['SSL_CERT_FILE'] = cert_path
    os.environ['REQUESTS_CA_BUNDLE'] = cert_path

    # Проверяем
    try:
        import urllib.request
        # Тестовый запрос
        response = urllib.request.urlopen('https://api.football-data.org/v4/competitions')
        print("✅ SSL работает! Можно делать запросы к API")
        return True
    except Exception as e:
        print(f"❌ SSL все еще не работает: {e}")

        # Альтернативный способ для macOS
        print("\n🔧 Пробуем альтернативный способ...")
        try:
            # Запускаем команду установки сертификатов Python
            import subprocess
            python_path = os.path.dirname(os.path.dirname(ssl.__file__))
            install_script = os.path.join(python_path, 'Install Certificates.command')

            if os.path.exists(install_script):
                subprocess.run(['sh', install_script])
                print("✅ Сертификаты установлены через Install Certificates.command")
            else:
                print(f"⚠️ Скрипт установки не найден: {install_script}")
        except Exception as e2:
            print(f"❌ Альтернативный способ не сработал: {e2}")

        return False

if __name__ == "__main__":
    fix_ssl_certificates()

    print("\n📝 Добавьте эти строки в начало bot/main.py:")
    print("import os")
    print("import certifi")
    print(f"os.environ['SSL_CERT_FILE'] = certifi.where()")
    print(f"os.environ['REQUESTS_CA_BUNDLE'] = certifi.where()")