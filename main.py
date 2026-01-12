#!/usr/bin/env python3
"""
Главный файл проекта генерации видео с AI.
Точка входа для запуска приложения с выбором интерфейса.
"""

import sys
import argparse
from pathlib import Path

# Добавление пути к модулям проекта
sys.path.insert(0, str(Path(__file__).parent))

from src.config_manager import get_config
from src.logger import get_logger
from src.interfaces.cli_interface import CLIInterface
from src.interfaces.web_interface import WebInterface
from src.interfaces.gui_interface import GUIInterface


def main():
    """Главная функция запуска приложения."""
    parser = argparse.ArgumentParser(
        description='Генератор видео с AI - автоматизированный конвейер создания видеороликов'
    )
    
    parser.add_argument(
        '--interface', '-i',
        choices=['cli', 'web', 'gui'],
        default='cli',
        help='Тип интерфейса для запуска (по умолчанию: cli)'
    )
    
    parser.add_argument(
        '--host',
        default=None,
        help='Хост для веб-интерфейса (по умолчанию из конфига)'
    )
    
    parser.add_argument(
        '--port', '-p',
        type=int,
        default=None,
        help='Порт для веб-интерфейса (по умолчанию из конфига)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Режим отладки (для веб-интерфейса)'
    )
    
    args = parser.parse_args()
    
    # Инициализация логгера
    logger = get_logger()
    logger.log_info("="*60)
    logger.log_info("Запуск генератора видео с AI")
    logger.log_info(f"Интерфейс: {args.interface}")
    logger.log_info("="*60)
    
    # Проверка конфигурации
    config = get_config()
    gemini_key = config.get_api_key('gemini')
    
    if not gemini_key:
        logger.log_warning("⚠️  API ключ Gemini не настроен!")
        logger.log_warning("Добавьте ключ в config.yaml или переменную окружения GEMINI_API_KEY")
        print("\n⚠️  ВНИМАНИЕ: API ключ Gemini не настроен!")
        print("Добавьте ключ в config.yaml или переменную окружения GEMINI_API_KEY")
        print("Продолжение работы с ограниченным функционалом...\n")
    
    # Запуск выбранного интерфейса
    try:
        if args.interface == 'cli':
            logger.log_info("Запуск CLI интерфейса...")
            cli = CLIInterface()
            cli.run()
        
        elif args.interface == 'web':
            logger.log_info("Запуск веб-интерфейса...")
            web = WebInterface()
            web.run(host=args.host, port=args.port, debug=args.debug)
        
        elif args.interface == 'gui':
            logger.log_info("Запуск GUI интерфейса...")
            gui = GUIInterface()
            gui.run()
    
    except KeyboardInterrupt:
        logger.log_info("Приложение остановлено пользователем")
        print("\n\nПриложение остановлено пользователем. До свидания!")
    
    except Exception as e:
        logger.log_error(f"Критическая ошибка: {e}")
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
