"""
Клиент для работы с Gemini API.
Используется для улучшения промптов и генерации метаданных.
"""

import google.generativeai as genai
from typing import Optional, List, Dict
from src.config_manager import get_config
from src.logger import get_logger


class GeminiClient:
    """Класс для работы с Gemini API."""
    
    def __init__(self):
        """Инициализация клиента Gemini."""
        self.config = get_config()
        self.logger = get_logger()
        
        api_key = self.config.get_api_key('gemini')
        if not api_key:
            raise ValueError("API ключ Gemini не найден в конфигурации!")
        
        # Настройка Gemini API
        genai.configure(api_key=api_key)
        
        # Инициализация модели
        try:
            self.model = genai.GenerativeModel('gemini-pro')
        except Exception as e:
            self.logger.log_error(f"Ошибка инициализации Gemini модели: {e}")
            raise
    
    def improve_prompt(self, user_prompt: str, style_description: str = "") -> str:
        """
        Улучшение пользовательского промпта с учетом стиля из базы знаний.
        
        Args:
            user_prompt: Исходный промпт от пользователя
            style_description: Описание стиля из базы знаний
            
        Returns:
            Улучшенный промпт
        """
        system_prompt = """Ты эксперт по созданию детальных промптов для генерации изображений.
Твоя задача - улучшить промпт пользователя, сделав его более детальным, конкретным и подходящим для AI-генерации изображений.

Требования к улучшенному промпту:
1. Добавь конкретные детали (освещение, цветовая гамма, стиль, композиция)
2. Укажи качество и детализацию (high quality, detailed, 4K и т.д.)
3. Сохрани основную идею пользователя
4. Промпт должен быть на английском языке (для лучшей совместимости с AI)
5. Длина промпта: 100-200 слов"""
        
        user_message = f"Исходный промпт пользователя:\n{user_prompt}\n\n"
        
        if style_description:
            user_message += f"Дополнительная информация о стиле:\n{style_description}\n\n"
        
        user_message += "Создай улучшенный промпт для генерации изображения."
        
        try:
            self.logger.log_info("Улучшение промпта через Gemini...")
            response = self.model.generate_content(f"{system_prompt}\n\n{user_message}")
            improved_prompt = response.text.strip()
            
            self.logger.log_info(f"Улучшенный промпт: {improved_prompt[:200]}...")
            return improved_prompt
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при улучшении промпта: {e}")
            # В случае ошибки возвращаем исходный промпт
            return user_prompt
    
    def generate_metadata(self, video_description: str, language: str = "ru") -> Dict[str, str]:
        """
        Генерация метаданных для YouTube (название, описание, теги).
        
        Args:
            video_description: Описание видео
            language: Язык для метаданных
            
        Returns:
            Словарь с метаданными: {'title': ..., 'description': ..., 'tags': ...}
        """
        system_prompt = f"""Ты эксперт по созданию контента для YouTube.
Создай привлекательные метаданные для видео на основе описания.

Язык метаданных: {language}

Требования:
1. Название: привлекательное, информативное, до 60 символов, с ключевыми словами
2. Описание: подробное описание (3-5 абзацев), первые 2 строки особенно важны для SEO
3. Теги: 10-15 релевантных тегов через запятую"""
        
        user_message = f"Описание видео:\n{video_description}\n\nСоздай метаданные для YouTube."
        
        try:
            self.logger.log_info("Генерация метаданных через Gemini...")
            response = self.model.generate_content(f"{system_prompt}\n\n{user_message}")
            result_text = response.text.strip()
            
            # Парсинг результата (ожидаем структурированный текст)
            metadata = self._parse_metadata(result_text, language)
            
            return metadata
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при генерации метаданных: {e}")
            return {
                'title': 'Видео без названия',
                'description': video_description,
                'tags': ''
            }
    
    def _parse_metadata(self, text: str, language: str) -> Dict[str, str]:
        """
        Парсинг метаданных из текста ответа Gemini.
        
        Args:
            text: Текст ответа от Gemini
            language: Язык метаданных
            
        Returns:
            Словарь с метаданными
        """
        metadata = {
            'title': '',
            'description': '',
            'tags': ''
        }
        
        lines = text.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Определяем секцию
            if 'название' in line.lower() or 'title' in line.lower() or 'заголовок' in line.lower():
                current_section = 'title'
                # Извлекаем название из той же строке или следующей
                parts = line.split(':', 1)
                if len(parts) > 1:
                    metadata['title'] = parts[1].strip()
                continue
            
            if 'описание' in line.lower() or 'description' in line.lower():
                current_section = 'description'
                parts = line.split(':', 1)
                if len(parts) > 1:
                    metadata['description'] = parts[1].strip() + '\n'
                continue
            
            if 'теги' in line.lower() or 'tags' in line.lower():
                current_section = 'tags'
                parts = line.split(':', 1)
                if len(parts) > 1:
                    metadata['tags'] = parts[1].strip()
                continue
            
            # Заполняем текущую секцию
            if current_section == 'title' and not metadata['title']:
                metadata['title'] = line
            elif current_section == 'description':
                metadata['description'] += line + '\n'
            elif current_section == 'tags' and not metadata['tags']:
                metadata['tags'] = line
        
        # Очистка и нормализация
        metadata['title'] = metadata['title'].strip()
        metadata['description'] = metadata['description'].strip()
        metadata['tags'] = metadata['tags'].strip()
        
        # Если парсинг не удался, используем весь текст как описание
        if not metadata['title'] and not metadata['description']:
            metadata['description'] = text
        
        return metadata
    
    def analyze_image_description(self, image_path: str) -> str:
        """
        Анализ изображения и генерация его описания.
        
        Args:
            image_path: Путь к изображению
            
        Returns:
            Описание изображения
        """
        try:
            import base64
            from PIL import Image
            
            # Загрузка изображения
            img = Image.open(image_path)
            
            # Используем Gemini Vision для анализа
            vision_model = genai.GenerativeModel('gemini-pro-vision')
            response = vision_model.generate_content([
                "Опиши это изображение детально: стиль, цвета, композицию, настроение.",
                img
            ])
            
            return response.text.strip()
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при анализе изображения: {e}")
            return "Не удалось проанализировать изображение."
