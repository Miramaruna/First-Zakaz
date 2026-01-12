"""
Менеджер конфигурации проекта.
Загружает настройки из config.yaml и переменных окружения.
"""

import os
import sys # Добавлен для определения платформы
import yaml
from pathlib import Path
from dotenv import load_dotenv
from typing import Dict, Any


class ConfigManager:
    """Класс для управления конфигурацией проекта."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        Инициализация менеджера конфигурации.
        
        Args:
            config_path: Путь к файлу конфигурации
        """
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        
        # Загрузка переменных окружения из .env
        load_dotenv()
        
        # Загрузка конфигурации
        self._load_config()
    
    def _load_config(self):
        """Загрузка конфигурации из файла."""
        if self.config_path.exists():
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            print(f"⚠️  Файл конфигурации {self.config_path} не найден. Используются значения по умолчанию.")
            self.config = self._get_default_config()
        
        # Переопределение значений из переменных окружения
        self._override_from_env()
        
        # Автоматическое определение и применение платформо-зависимых настроек
        self._apply_platform_settings()

        # Создание директорий, если их нет
        self._ensure_directories()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Возвращает конфигурацию по умолчанию."""
        return {
            'api_keys': {
                'gemini': os.getenv('GEMINI_API_KEY', ''),
                'google_cloud': os.getenv('GOOGLE_CLOUD_API_KEY', '')
            },
            'paths': {
                'reference_images': 'reference_images/',
                'workspace': 'workspace/',
                'publish': 'publish/',
                'logs': 'logs/'
            },
            'generation': {
                'image_resolution': {'width': 1920, 'height': 1080},
                'upscaled_resolution': {'width': 3840, 'height': 2160},
                'video_short_duration': 10,
                'video_long_duration': 60,
                'video_fps': 60
            },
            'colab': {
                'enabled': True,
                'notebook_url': '',
                'api_key': ''
            },
            'web': {
                'host': 'localhost',
                'port': 5000,
                'auth_token': ''
            },
            'metadata': {
                'language': 'ru'
            }
        }
    
    def _override_from_env(self):
        """Переопределение значений из переменных окружения."""
        if 'GEMINI_API_KEY' in os.environ:
            self.config.setdefault('api_keys', {})['gemini'] = os.environ['GEMINI_API_KEY']
        if 'GOOGLE_CLOUD_API_KEY' in os.environ:
            self.config.setdefault('api_keys', {})['google_cloud'] = os.environ['GOOGLE_CLOUD_API_KEY']
    
    def _ensure_directories(self):
        """Создание необходимых директорий."""
        paths = self.config.get('paths', {})
        for key, path in paths.items():
            Path(path).mkdir(parents=True, exist_ok=True)
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Получение значения конфигурации по пути.
        
        Args:
            key_path: Путь к значению (например, 'api_keys.gemini')
            default: Значение по умолчанию, если ключ не найден
            
        Returns:
            Значение конфигурации или default
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_api_key(self, service: str) -> str:
        """
        Получение API ключа для сервиса.
        
        Args:
            service: Название сервиса ('gemini', 'google_cloud')
            
        Returns:
            API ключ или пустая строка
        """
        return self.config.get('api_keys', {}).get(service, '')
    
    def get_path(self, name: str) -> Path:
        """
        Получение пути к директории.
        
        Args:
            name: Название директории ('reference_images', 'workspace', 'publish', 'logs')
            
        Returns:
            Path объект
        """
        path_str = self.config.get('paths', {}).get(name, '')
        # Возможно, здесь нужно будет учесть project_root, если пути станут абсолютными
        return Path(path_str)

    def _detect_os(self) -> str:
        """
        Определение текущей операционной системы.
        
        Returns:
            Строка, представляющая ОС ('ubuntu', 'macos', 'windows', 'other')
        """
        if sys.platform.startswith('linux'):
            # Дополнительная проверка на Ubuntu, если нужно более точно
            # Например, через чтение /etc/os-release
            return 'ubuntu'
        elif sys.platform == 'darwin':
            return 'macos'
        elif sys.platform == 'win32':
            return 'windows'
        return 'other'

    def _apply_platform_settings(self):
        """
        Применение платформо-зависимых настроек.
        """
        platform_settings = self.config.get('platform_settings', {})
        default_os_setting = platform_settings.get('default_os', 'auto')

        current_os = self._detect_os()
        target_os = None

        if default_os_setting == 'auto':
            target_os = current_os
        elif default_os_setting in ['ubuntu', 'macos', 'windows']:
            target_os = default_os_setting

        if target_os and target_os in platform_settings:
            specific_settings = platform_settings[target_os]
            # Объединяем платформо-специфичные настройки с основной конфигурацией
            # Приоритет отдается специфичным настройкам
            for key, value in specific_settings.items():
                if isinstance(value, dict) and key in self.config and isinstance(self.config[key], dict):
                    self.config[key].update(value)
                else:
                    self.config[key] = value
            self.config['current_os'] = target_os # Сохраняем определенную ОС в конфиге
            print(f"[ConfigManager] Применены настройки для платформы: {target_os}")
        else:
            print(f"[ConfigManager] Не удалось применить платформо-специфичные настройки для '{target_os or default_os_setting}'.")
            self.config['current_os'] = current_os # Сохраняем текущую ОС в конфиге


# Глобальный экземпляр менеджера конфигурации
_config_manager = None


def get_config() -> ConfigManager:
    """
    Получение глобального экземпляра менеджера конфигурации.
    
    Returns:
        ConfigManager экземпляр
    """
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager
