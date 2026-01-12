"""
Этап 3-4: Генерация видео.
Генерация короткого (8-10 сек) и длинного (40-60 сек) видео на основе изображения и промпта.
"""

import os
import time
from pathlib import Path
from typing import Optional, List, Dict
import ffmpeg

from src.config_manager import get_config
from src.logger import get_logger


class VideoGenerator:
    """Класс для генерации видео на основе изображения и промпта."""
    
    def __init__(self):
        """Инициализация генератора видео."""
        self.config = get_config()
        self.logger = get_logger()
        
        self.workspace_path = self.config.get_path('workspace')
        self.short_duration = self.config.get('generation.video_short_duration', 10)
        self.long_duration = self.config.get('generation.video_long_duration', 60)
        self.fps = self.config.get('generation.video_fps', 60)
        self.resolution = (1920, 1080)
    
    def generate_short_video(self, image_path: str, animation_prompt: str) -> Optional[str]:
        """
        Генерация короткого видео (8-10 секунд).
        
        Args:
            image_path: Путь к изображению-основе
            animation_prompt: Промпт для анимации изображения
            
        Returns:
            Путь к сгенерированному видео или None
        """
        self.logger.log_info(f"Генерация короткого видео ({self.short_duration} сек)...")
        
        try:
            # TODO: Интеграция с реальным API генерации видео (например, Google Veo)
            # Пример структуры:
            # from google.cloud import aiplatform
            # video_response = veo_model.generate_video(
            #     image_path=image_path,
            #     prompt=animation_prompt,
            #     duration=self.short_duration,
            #     resolution=self.resolution
            # )
            
            # Временная заглушка: создание видео из статического изображения
            self.logger.log_warning("⚠️  Используется заглушка для генерации видео. Требуется интеграция с реальным API.")
            
            output_path = self._create_video_from_image(image_path, duration=self.short_duration)
            
            if output_path:
                self.logger.log_info(f"✅ Короткое видео создано: {output_path}")
            else:
                self.logger.log_error("❌ Не удалось создать видео")
            
            return output_path
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при генерации короткого видео: {e}")
            return None
    
    def generate_long_video(self, image_path: str, animation_prompt: str, 
                           base_short_video: Optional[str] = None) -> Optional[str]:
        """
        Генерация длинного видео (40-60 секунд).
        
        Args:
            image_path: Путь к изображению-основе
            animation_prompt: Промпт для анимации
            base_short_video: Опционально, путь к короткому видео для расширения
            
        Returns:
            Путь к сгенерированному видео или None
        """
        self.logger.log_info(f"Генерация длинного видео ({self.long_duration} сек)...")
        
        try:
            # Если есть короткое видео, можно использовать его как основу
            if base_short_video and os.path.exists(base_short_video):
                self.logger.log_info("Использование короткого видео как основы...")
                # TODO: Расширение короткого видео до длинного через API
            
            # Генерация нового длинного видео
            # TODO: Интеграция с реальным API
            
            # Временная заглушка
            output_path = self._create_video_from_image(image_path, duration=self.long_duration)
            
            if output_path:
                self.logger.log_info(f"✅ Длинное видео создано: {output_path}")
            else:
                self.logger.log_error("❌ Не удалось создать длинное видео")
            
            return output_path
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при генерации длинного видео: {e}")
            return None
    
    def _create_video_from_image(self, image_path: str, duration: int) -> Optional[str]:
        """
        Создание видео из статического изображения (временная заглушка).
        
        Args:
            image_path: Путь к изображению
            duration: Длительность видео в секундах
            
        Returns:
            Путь к созданному видео
        """
        output_dir = self.workspace_path / "generated_videos"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = output_dir / f"video_{duration}s_{int(time.time())}.mp4"
        
        try:
            # Использование ffmpeg для создания видео из изображения
            (
                ffmpeg
                .input(image_path, loop=1, t=duration, framerate=self.fps)
                .output(
                    str(output_path),
                    vcodec='libx264',
                    pix_fmt='yuv420p',
                    r=self.fps,
                    **{'qscale:v': 2}
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при создании видео через ffmpeg: {e}")
            return None
    
    def add_audio_tracks(self, video_path: str, audio_tracks: List[Dict[str, any]]) -> Optional[str]:
        """
        Добавление аудиодорожек к видео.
        
        Args:
            video_path: Путь к видео
            audio_tracks: Список словарей с данными о дорожках:
                         [{'path': 'audio1.mp3', 'volume': 0.8}, ...]
                         volume от 0.0 до 1.0 (0-100%)
        
        Returns:
            Путь к видео с аудио или None
        """
        if not audio_tracks:
            return video_path
        
        self.logger.log_info(f"Добавление {len(audio_tracks)} аудиодорожек...")
        
        try:
            output_path = Path(video_path).with_stem(Path(video_path).stem + '_with_audio')
            
            # Получение длительности видео
            probe = ffmpeg.probe(video_path)
            video_duration = float(probe['streams'][0]['duration'])
            
            # Создание списка входных файлов
            inputs = [ffmpeg.input(video_path)]
            audio_streams = []
            
            for i, track in enumerate(audio_tracks):
                audio_path = track['path']
                volume = track.get('volume', 1.0)  # 0.0 - 1.0
                
                if not os.path.exists(audio_path):
                    self.logger.log_warning(f"Аудиофайл не найден: {audio_path}")
                    continue
                
                audio_input = ffmpeg.input(audio_path)
                
                # Обрезка/растягивание аудио до длительности видео
                audio_processed = audio_input.audio.filter('aloop', loop=-1, size=2e+09)
                audio_processed = audio_processed.filter('atrim', duration=video_duration)
                audio_processed = audio_processed.filter('volume', volume=volume)
                
                audio_streams.append(audio_processed)
            
            if not audio_streams:
                self.logger.log_warning("Не найдено валидных аудиодорожек")
                return video_path
            
            # Микширование аудиодорожек
            if len(audio_streams) > 1:
                audio_mixed = ffmpeg.filter(audio_streams, 'amix', inputs=len(audio_streams))
            else:
                audio_mixed = audio_streams[0]
            
            # Объединение видео и аудио
            output = ffmpeg.output(
                inputs[0].video,
                audio_mixed,
                str(output_path),
                vcodec='copy',
                acodec='aac',
                strict='experimental'
            )
            
            ffmpeg.run(output, overwrite_output=True, quiet=True)
            
            self.logger.log_info(f"✅ Аудиодорожки добавлены: {output_path}")
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при добавлении аудио: {e}")
            return None
