"""
Этап 1: Генерация изображений.
Генерация 4 вариантов изображения на основе улучшенного промпта.
"""

import os
import time
from pathlib import Path
from typing import List, Optional
from PIL import Image
import requests

from src.config_manager import get_config
from src.logger import get_logger
from src.gemini_client import GeminiClient


class ImageGenerator:
    """Класс для генерации изображений через AI API."""
    
    def __init__(self):
        """Инициализация генератора изображений."""
        self.config = get_config()
        self.logger = get_logger()
        self.gemini_client = GeminiClient()
        
        self.workspace_path = self.config.get_path('workspace')
        self.width = self.config.get('generation.image_resolution.width', 1920)
        self.height = self.config.get('generation.image_resolution.height', 1080)
    
    def generate_images(self, user_prompt: str, style_description: str = "", num_images: int = 4) -> List[str]:
        """
        Генерация нескольких вариантов изображений.
        
        Args:
            user_prompt: Исходный промпт пользователя
            style_description: Описание стиля из базы знаний
            num_images: Количество изображений для генерации
            
        Returns:
            Список путей к сгенерированным изображениям
        """
        self.logger.log_info(f"Генерация {num_images} вариантов изображений...")
        
        # Улучшение промпта через Gemini
        improved_prompt = self.gemini_client.improve_prompt(user_prompt, style_description)
        self.logger.log_info(f"Улучшенный промпт: {improved_prompt[:200]}...")
        
        # Генерация изображений
        generated_images = []
        
        for i in range(num_images):
            self.logger.log_info(f"Генерация варианта {i+1}/{num_images}...")
            
            try:
                image_path = self._generate_single_image(improved_prompt, variant=i+1)
                if image_path:
                    generated_images.append(image_path)
                    self.logger.log_info(f"✅ Вариант {i+1} создан: {image_path}")
                else:
                    self.logger.log_warning(f"⚠️  Не удалось создать вариант {i+1}")
            
            except Exception as e:
                self.logger.log_error(f"Ошибка при генерации варианта {i+1}: {e}")
            
            # Небольшая задержка между запросами
            if i < num_images - 1:
                time.sleep(2)
        
        if generated_images:
            self.logger.log_info(f"✅ Успешно создано {len(generated_images)} изображений.")
        else:
            self.logger.log_error("❌ Не удалось создать ни одного изображения.")
        
        return generated_images
    
    def _generate_single_image(self, prompt: str, variant: int = 1) -> Optional[str]:
        """
        Генерация одного изображения.
        
        Примечание: Здесь нужно интегрировать реальный API для генерации изображений.
        В качестве примера используется заглушка, которую нужно заменить на реальную интеграцию
        с Google Imagen API или другим сервисом.
        
        Args:
            prompt: Промпт для генерации
            variant: Номер варианта
            
        Returns:
            Путь к сохраненному изображению или None
        """
        # TODO: Интеграция с реальным API генерации изображений
        # Пример для Google Imagen API:
        # from google.cloud import aiplatform
        # from vertexai.preview import generative_models
        # 
        # model = generative_models.GenerativeModel("imagegeneration@001")
        # response = model.generate_images(
        #     prompt=prompt,
        #     number_of_images=1,
        #     aspect_ratio="16:9"
        # )
        # image = response.images[0]
        
        # Временная заглушка: создание тестового изображения
        # В реальной реализации здесь должен быть вызов API
        self.logger.log_warning("⚠️  Используется заглушка для генерации изображения. Требуется интеграция с реальным API.")
        
        # Создание простого тестового изображения
        output_dir = self.workspace_path / "generated_images"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        image_path = output_dir / f"image_variant_{variant}_{int(time.time())}.png"
        
        # Создание цветного изображения с текстом (для демонстрации)
        img = Image.new('RGB', (self.width, self.height), color=(50, 50, 100))
        
        # Сохранение
        img.save(image_path)
        
        self.logger.log_info(f"Создано тестовое изображение: {image_path}")
        self.logger.log_warning("ВНИМАНИЕ: Это тестовое изображение. Для реальной генерации требуется настройка API.")
        
        return str(image_path)
    
    def select_image(self, image_paths: List[str], selection: int) -> Optional[str]:
        """
        Выбор одного изображения из списка.
        
        Args:
            image_paths: Список путей к изображениям
            selection: Номер выбранного изображения (1-based)
            
        Returns:
            Путь к выбранному изображению или None
        """
        if not image_paths:
            return None
        
        if 1 <= selection <= len(image_paths):
            selected_path = image_paths[selection - 1]
            self.logger.log_info(f"Выбрано изображение: {selected_path}")
            
            # Копирование в рабочую директорию как финальное
            final_path = self.workspace_path / "selected_image.png"
            img = Image.open(selected_path)
            img.save(final_path)
            
            return str(final_path)
        
        return None
