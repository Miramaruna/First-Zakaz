"""
Главный контроллер pipeline.
Управляет последовательным выполнением всех этапов конвейера.
"""

from typing import Optional, List, Dict
from pathlib import Path

from src.config_manager import get_config
from src.logger import get_logger
from src.stage0_knowledge_base import KnowledgeBase
from src.stage1_image_generation import ImageGenerator
from src.stage2_image_upscale import ImageUpscaler
from src.stage3_4_video_generation import VideoGenerator
from src.stage5_video_upscale import VideoUpscaler
from src.stage6_long_video import LongVideoCreator
from src.stage7_intro_metadata import IntroAndMetadataGenerator


class PipelineController:
    """Главный контроллер для управления pipeline."""
    
    def __init__(self):
        """Инициализация контроллера pipeline."""
        self.config = get_config()
        self.logger = get_logger()
        
        # Инициализация модулей этапов
        self.knowledge_base = KnowledgeBase()
        self.image_generator = ImageGenerator()
        self.image_upscaler = ImageUpscaler()
        self.video_generator = VideoGenerator()
        self.video_upscaler = VideoUpscaler()
        self.long_video_creator = LongVideoCreator()
        self.intro_metadata_gen = IntroAndMetadataGenerator()
        
        # Состояние pipeline
        self.current_image_path: Optional[str] = None
        self.current_upscaled_image_path: Optional[str] = None
        self.current_short_video_path: Optional[str] = None
        self.current_long_video_path: Optional[str] = None
        self.current_4k_video_path: Optional[str] = None
    
    def run_full_pipeline(self, user_prompt: str, animation_prompt: str = "",
                         duration_minutes: int = 180, audio_tracks: List[Dict] = None,
                         auto_confirm: bool = False) -> Optional[str]:
        """
        Запуск полного pipeline от начала до конца.
        
        Args:
            user_prompt: Промпт пользователя для генерации изображения
            animation_prompt: Промпт для анимации (опционально)
            duration_minutes: Длительность длинного видео в минутах
            audio_tracks: Список аудиодорожек для наложения
            auto_confirm: Автоматическое подтверждение всех этапов (для планировщика)
        
        Returns:
            Путь к финальному видео или None
        """
        self.logger.start_stage("FULL_PIPELINE", "Полный pipeline создания видео")
        
        try:
            # Этап 0: База знаний
            if not self._confirm_step("Этап 0: Загрузить базу знаний?", auto_confirm):
                return None
            
            self.logger.start_stage("STAGE_0", "База знаний")
            if not self.knowledge_base.load_references():
                self.logger.log_warning("База знаний пуста, продолжаем без неё")
            style_description = self.knowledge_base.get_style_description()
            self.logger.end_stage(self.logger.STATUS_SUCCESS)
            
            # Этап 1: Генерация изображений
            if not self._confirm_step("Этап 1: Сгенерировать изображения?", auto_confirm):
                return None
            
            self.logger.start_stage("STAGE_1", "Генерация изображений")
            generated_images = self.image_generator.generate_images(user_prompt, style_description)
            
            if not generated_images:
                self.logger.end_stage(self.logger.STATUS_ERROR, "Не удалось создать изображения")
                return None
            
            # Выбор изображения (в реальном интерфейсе это делается пользователем)
            if not auto_confirm:
                # В реальности здесь будет выбор пользователя через интерфейс
                selection = 1  # По умолчанию первое изображение
            else:
                selection = 1
            
            self.current_image_path = self.image_generator.select_image(generated_images, selection)
            self.logger.end_stage(self.logger.STATUS_SUCCESS)
            
            if not self.current_image_path:
                return None
            
            # Этап 2: Апскейл изображения
            if not self._confirm_step("Этап 2: Апскейлить изображение до 4K?", auto_confirm):
                return None
            
            self.logger.start_stage("STAGE_2", "Апскейл изображения")
            self.current_upscaled_image_path = self.image_upscaler.upscale_image(self.current_image_path)
            self.logger.end_stage(self.logger.STATUS_SUCCESS if self.current_upscaled_image_path else self.logger.STATUS_ERROR)
            
            # Этап 3: Генерация короткого видео
            if not self._confirm_step("Этап 3: Сгенерировать короткое видео (8-10 сек)?", auto_confirm):
                return None
            
            if not animation_prompt:
                animation_prompt = user_prompt  # Используем тот же промпт, если не указан
            
            self.logger.start_stage("STAGE_3", "Генерация короткого видео")
            image_for_video = self.current_upscaled_image_path or self.current_image_path
            self.current_short_video_path = self.video_generator.generate_short_video(
                image_for_video, animation_prompt
            )
            
            # Добавление аудио (если есть)
            if self.current_short_video_path and audio_tracks:
                self.current_short_video_path = self.video_generator.add_audio_tracks(
                    self.current_short_video_path, audio_tracks
                )
            
            self.logger.end_stage(self.logger.STATUS_SUCCESS if self.current_short_video_path else self.logger.STATUS_ERROR)
            
            if not self.current_short_video_path:
                return None
            
            # Этап 4: Генерация длинного видео (40-60 сек)
            if not self._confirm_step("Этап 4: Сгенерировать длинное видео (40-60 сек)?", auto_confirm):
                return None
            
            self.logger.start_stage("STAGE_4", "Генерация длинного видео")
            self.current_long_video_path = self.video_generator.generate_long_video(
                image_for_video, animation_prompt, self.current_short_video_path
            )
            self.logger.end_stage(self.logger.STATUS_SUCCESS if self.current_long_video_path else self.logger.STATUS_ERROR)
            
            if not self.current_long_video_path:
                return None
            
            # Этап 5: Апскейл видео до 4K
            if not self._confirm_step("Этап 5: Апскейлить видео до 4K?", auto_confirm):
                return None
            
            self.logger.start_stage("STAGE_5", "Апскейл видео до 4K")
            audio_path = self.current_long_video_path  # Аудио уже в видео
            self.current_4k_video_path = self.video_upscaler.upscale_video(
                self.current_long_video_path, audio_path
            )
            self.logger.end_stage(self.logger.STATUS_SUCCESS if self.current_4k_video_path else self.logger.STATUS_ERROR)
            
            # Этап 6: Создание сверхдлинного видео
            if not self._confirm_step(f"Этап 6: Создать сверхдлинное видео ({duration_minutes} мин)?", auto_confirm):
                return None
            
            self.logger.start_stage("STAGE_6", f"Создание длинного видео ({duration_minutes} мин)")
            
            # Генерация заставки для длинного видео
            intro_video_path = self.intro_metadata_gen.generate_intro(user_prompt)
            
            final_video_path = self.long_video_creator.create_long_video(
                self.current_4k_video_path or self.current_long_video_path,
                duration_minutes,
                intro_video_path
            )
            self.logger.end_stage(self.logger.STATUS_SUCCESS if final_video_path else self.logger.STATUS_ERROR)
            
            # Этап 7: Метаданные
            if not self._confirm_step("Этап 7: Сгенерировать метаданные для YouTube?", auto_confirm):
                return final_video_path
            
            self.logger.start_stage("STAGE_7", "Генерация метаданных")
            metadata = self.intro_metadata_gen.generate_metadata(user_prompt)
            if final_video_path:
                self.intro_metadata_gen.save_metadata(metadata, final_video_path)
            self.logger.end_stage(self.logger.STATUS_SUCCESS)
            
            self.logger.end_stage(self.logger.STATUS_SUCCESS, f"Pipeline завершен. Результат: {final_video_path}")
            
            return final_video_path
        
        except Exception as e:
            self.logger.log_error(f"Критическая ошибка в pipeline: {e}")
            self.logger.end_stage(self.logger.STATUS_ERROR, str(e))
            return None
    
    def _confirm_step(self, message: str, auto_confirm: bool = False) -> bool:
        """
        Запрос подтверждения для выполнения этапа.
        
        Args:
            message: Сообщение с вопросом
            auto_confirm: Автоматическое подтверждение (для планировщика)
        
        Returns:
            True если подтверждено, False в противном случае
        """
        if auto_confirm:
            return True
        
        # В реальном интерфейсе здесь будет запрос через UI/CLI
        # Пока возвращаем True для демонстрации
        print(f"\n{message}")
        print("Подтвердите выполнение (в реальном интерфейсе будет выбор)...")
        return True
