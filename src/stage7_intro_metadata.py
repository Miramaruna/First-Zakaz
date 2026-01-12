"""
Этап 7: Заставка и метаданные.
Генерация заставки и метаданных для YouTube через Gemini.
"""

import os
import time
from pathlib import Path
from typing import Optional, Dict
from datetime import datetime

from src.config_manager import get_config
from src.logger import get_logger
from src.gemini_client import GeminiClient


class IntroAndMetadataGenerator:
    """Класс для генерации заставки и метаданных."""
    
    def __init__(self):
        """Инициализация генератора заставки и метаданных."""
        self.config = get_config()
        self.logger = get_logger()
        self.gemini_client = GeminiClient()
        
        self.workspace_path = self.config.get_path('workspace')
        self.language = self.config.get('metadata.language', 'ru')
    
    def generate_intro(self, video_description: str, duration: int = 5) -> Optional[str]:
        """
        Генерация заставки для видео.
        
        Args:
            video_description: Описание видео для заставки
            duration: Длительность заставки в секундах (3-5 сек)
        
        Returns:
            Путь к созданной заставке или None
        """
        self.logger.log_info(f"Генерация заставки ({duration} сек)...")
        
        try:
            # TODO: Интеграция с реальным API для генерации заставки
            # Можно использовать:
            # 1. Генерацию изображения через Imagen
            # 2. Анимацию изображения через Veo
            # 3. Шаблоны заставок
            
            # Временная заглушка: создание простой заставки из текста
            self.logger.log_warning("⚠️  Используется заглушка для заставки. Требуется интеграция с API.")
            
            intro_path = self._create_simple_intro(video_description, duration)
            
            if intro_path:
                self.logger.log_info(f"✅ Заставка создана: {intro_path}")
            else:
                self.logger.log_error("❌ Не удалось создать заставку")
            
            return intro_path
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при генерации заставки: {e}")
            return None
    
    def _create_simple_intro(self, description: str, duration: int) -> Optional[str]:
        """
        Создание простой заставки (временная заглушка).
        
        Args:
            description: Описание видео
            duration: Длительность в секундах
        
        Returns:
            Путь к созданной заставке
        """
        try:
            from PIL import Image, ImageDraw, ImageFont
            import ffmpeg
            
            # Создание изображения для заставки
            width, height = 1920, 1080
            img = Image.new('RGB', (width, height), color=(30, 30, 50))
            draw = ImageDraw.Draw(img)
            
            # Попытка использовать системный шрифт из конфига
            font_path_large = self.config.get('font_path_large', None)
            font_path_small = self.config.get('font_path_small', None)

            try:
                if font_path_large:
                    font_large = ImageFont.truetype(font_path_large, 80)
                else:
                    font_large = ImageFont.load_default()

                if font_path_small:
                    font_small = ImageFont.truetype(font_path_small, 50)
                else:
                    font_small = ImageFont.load_default()
            except Exception as font_e:
                self.logger.log_warning(f"Не удалось загрузить шрифты из конфига: {font_e}. Используются стандартные шрифты.")
                font_large = ImageFont.load_default()
                font_small = ImageFont.load_default()
            
            # Текст на заставке
            title_text = description[:50] + "..." if len(description) > 50 else description
            
            # Центрирование текста
            bbox = draw.textbbox((0, 0), title_text, font=font_large)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            x = (width - text_width) // 2
            y = (height - text_height) // 2
            
            # Рисование текста
            draw.text((x, y), title_text, fill=(255, 255, 255), font=font_large)
            
            # Сохранение изображения
            intro_image_path = self.workspace_path / "intro_image.png"
            img.save(intro_image_path)
            
            # Создание видео из изображения
            intro_video_path = self.workspace_path / "intro.mp4"
            
            (
                ffmpeg
                .input(str(intro_image_path), loop=1, t=duration, framerate=30)
                .output(
                    str(intro_video_path),
                    vcodec='libx264',
                    pix_fmt='yuv420p',
                    r=30
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            return str(intro_video_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при создании простой заставки: {e}")
            return None
    
    def generate_metadata(self, video_description: str) -> Dict[str, str]:
        """
        Генерация метаданных для YouTube через Gemini.
        
        Args:
            video_description: Описание видео
        
        Returns:
            Словарь с метаданными: {'title': ..., 'description': ..., 'tags': ...}
        """
        self.logger.log_info("Генерация метаданных для YouTube...")
        
        try:
            metadata = self.gemini_client.generate_metadata(video_description, self.language)
            
            if metadata:
                self.logger.log_info("✅ Метаданные сгенерированы:")
                self.logger.log_info(f"  Название: {metadata.get('title', 'N/A')[:60]}...")
                self.logger.log_info(f"  Описание: {len(metadata.get('description', ''))} символов")
                self.logger.log_info(f"  Теги: {metadata.get('tags', 'N/A')[:60]}...")
            
            return metadata
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при генерации метаданных: {e}")
            return {
                'title': 'Видео без названия',
                'description': video_description,
                'tags': ''
            }
    
    def save_metadata(self, metadata: Dict[str, str], video_path: str) -> str:
        """
        Сохранение метаданных в файл рядом с видео.
        
        Args:
            metadata: Словарь с метаданными
            video_path: Путь к видео
        
        Returns:
            Путь к файлу с метаданными
        """
        video_file = Path(video_path)
        metadata_path = video_file.parent / f"{video_file.stem}_metadata.txt"
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            f.write("=== МЕТАДАННЫЕ ДЛЯ YOUTUBE ===\n\n")
            f.write(f"Название:\n{metadata.get('title', '')}\n\n")
            f.write(f"Описание:\n{metadata.get('description', '')}\n\n")
            f.write(f"Теги:\n{metadata.get('tags', '')}\n\n")
            f.write(f"Дата создания: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        self.logger.log_info(f"Метаданные сохранены: {metadata_path}")
        return str(metadata_path)
    
    def load_intro_template(self, template_name: str) -> Optional[str]:
        """
        Загрузка шаблона заставки.
        
        Args:
            template_name: Название шаблона
        
        Returns:
            Путь к шаблону заставки или None
        """
        templates_dir = Path("templates") / "intros"
        
        if not templates_dir.exists():
            templates_dir.mkdir(parents=True, exist_ok=True)
            self.logger.log_warning(f"Директория шаблонов не найдена. Создана: {templates_dir}")
            return None
        
        template_path = templates_dir / f"{template_name}.mp4"
        
        if template_path.exists():
            return str(template_path)
        else:
            self.logger.log_warning(f"Шаблон не найден: {template_path}")
            return None
