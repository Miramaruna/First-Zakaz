"""
Этап 6: Создание сверхдлинного видео (3-24 часа).
Дублирование и склейка короткого видео для создания длинного контента.
"""

import os
import time
from pathlib import Path
from typing import Optional
import ffmpeg
import math

from src.config_manager import get_config
from src.logger import get_logger


class LongVideoCreator:
    """Класс для создания сверхдлинных видео (3-24 часа)."""
    
    def __init__(self):
        """Инициализация создателя длинных видео."""
        self.config = get_config()
        self.logger = get_logger()
        
        self.workspace_path = self.config.get_path('workspace')
        self.publish_path = self.config.get_path('publish')
    
    def create_long_video(self, base_video_path: str, duration_minutes: int, 
                         intro_video_path: Optional[str] = None) -> Optional[str]:
        """
        Создание сверхдлинного видео заданной длительности.
        
        Args:
            base_video_path: Путь к базовому видео (40-60 сек), которое будет дублироваться
            duration_minutes: Желаемая длительность в минутах (от 180 до 1560 = 3-24 часа)
            intro_video_path: Опционально, путь к заставке/интро (40 сек)
        
        Returns:
            Путь к созданному длинному видео или None
        """
        # Проверка диапазона длительности
        if duration_minutes < 180 or duration_minutes > 1560:
            self.logger.log_error(f"Длительность должна быть от 180 до 1560 минут, получено: {duration_minutes}")
            return None
        
        if not os.path.exists(base_video_path):
            self.logger.log_error(f"Базовое видео не найдено: {base_video_path}")
            return None
        
        self.logger.log_info(f"Создание длинного видео длительностью {duration_minutes} минут...")
        
        try:
            # Получение длительности базового видео
            probe = ffmpeg.probe(base_video_path)
            base_duration = float(probe['streams'][0].get('duration', 60))
            base_duration_minutes = base_duration / 60
            
            # Расчет количества повторений
            # Сначала создаем проверенный бесшовный стык (2 повторения)
            self.logger.log_info("Шаг 1: Создание бесшовного стыка (2 повторения)...")
            seamless_segment_path = self._create_seamless_segment(base_video_path)
            
            if not seamless_segment_path:
                self.logger.log_error("Не удалось создать бесшовный сегмент")
                return None
            
            # Проверка длительности сегмента
            probe_segment = ffmpeg.probe(seamless_segment_path)
            segment_duration = float(probe_segment['streams'][0].get('duration', 60))
            segment_duration_minutes = segment_duration / 60
            
            # Расчет необходимого количества повторений сегмента
            repetitions_needed = math.ceil(duration_minutes / segment_duration_minutes)
            
            self.logger.log_info(f"Шаг 2: Дублирование сегмента {repetitions_needed} раз...")
            
            # Дублирование сегмента
            repeated_video_path = self._repeat_video(seamless_segment_path, repetitions_needed)
            
            if not repeated_video_path:
                self.logger.log_error("Не удалось создать повторенное видео")
                return None
            
            # Обрезка до нужной длительности (если получилось длиннее)
            final_video_path = self._trim_video(repeated_video_path, duration_minutes * 60)
            
            # Шаг 3: Добавление заставки (если есть)
            if intro_video_path and os.path.exists(intro_video_path):
                self.logger.log_info("Шаг 3: Добавление заставки...")
                final_video_path = self._add_intro(final_video_path, intro_video_path)
            
            # Сохранение в папку publish с датой
            from datetime import datetime
            date_str = datetime.now().strftime('%Y%m%d')
            publish_dir = self.publish_path / date_str
            publish_dir.mkdir(parents=True, exist_ok=True)
            
            final_output_path = publish_dir / f"long_video_{duration_minutes}min_{int(time.time())}.mp4"
            
            if final_video_path and os.path.exists(final_video_path):
                import shutil
                shutil.move(final_video_path, final_output_path)
                self.logger.log_info(f"✅ Длинное видео создано: {final_output_path}")
                return str(final_output_path)
            else:
                self.logger.log_error("Не удалось создать финальное видео")
                return None
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при создании длинного видео: {e}")
            return None
    
    def _create_seamless_segment(self, video_path: str) -> Optional[str]:
        """
        Создание бесшовного сегмента из 2 повторений видео.
        Это позволяет проверить качество стыка перед массовым дублированием.
        
        Args:
            video_path: Путь к базовому видео
        
        Returns:
            Путь к бесшовному сегменту (2 повторения)
        """
        try:
            output_path = self.workspace_path / "seamless_segment.mp4"
            
            # Создание списка файлов для concat
            concat_list_path = self.workspace_path / "concat_list.txt"
            with open(concat_list_path, 'w') as f:
                f.write(f"file '{os.path.abspath(video_path)}'\n")
                f.write(f"file '{os.path.abspath(video_path)}'\n")
            
            # Склейка через concat demuxer
            (
                ffmpeg
                .input(str(concat_list_path), format='concat', safe=0)
                .output(
                    str(output_path),
                    vcodec='copy',
                    acodec='copy'
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            # Удаление временного файла
            concat_list_path.unlink()
            
            self.logger.log_info(f"Бесшовный сегмент создан: {output_path}")
            self.logger.log_info("⚠️  ВАЖНО: Проверьте качество стыка в созданном сегменте перед продолжением!")
            
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при создании бесшовного сегмента: {e}")
            return None
    
    def _repeat_video(self, video_path: str, repetitions: int) -> Optional[str]:
        """
        Дублирование видео заданное количество раз.
        
        Args:
            video_path: Путь к видео
            repetitions: Количество повторений
        
        Returns:
            Путь к повторенному видео
        """
        try:
            output_path = self.workspace_path / "repeated_video.mp4"
            
            # Создание списка файлов для concat
            concat_list_path = self.workspace_path / "concat_list.txt"
            with open(concat_list_path, 'w') as f:
                abs_path = os.path.abspath(video_path)
                for _ in range(repetitions):
                    f.write(f"file '{abs_path}'\n")
            
            # Склейка через concat demuxer (быстрее, чем рекодирование)
            (
                ffmpeg
                .input(str(concat_list_path), format='concat', safe=0)
                .output(
                    str(output_path),
                    vcodec='copy',
                    acodec='copy'
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            # Удаление временного файла
            concat_list_path.unlink()
            
            self.logger.log_info(f"Видео повторено {repetitions} раз")
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при повторении видео: {e}")
            return None
    
    def _trim_video(self, video_path: str, duration_seconds: float) -> Optional[str]:
        """
        Обрезка видео до заданной длительности.
        
        Args:
            video_path: Путь к видео
            duration_seconds: Длительность в секундах
        
        Returns:
            Путь к обрезанному видео
        """
        try:
            # Получение текущей длительности
            probe = ffmpeg.probe(video_path)
            current_duration = float(probe['streams'][0].get('duration', 0))
            
            # Если видео короче нужной длительности, возвращаем как есть
            if current_duration <= duration_seconds:
                return video_path
            
            output_path = self.workspace_path / "trimmed_video.mp4"
            
            # Обрезка
            (
                ffmpeg
                .input(video_path, t=duration_seconds)
                .output(
                    str(output_path),
                    vcodec='copy',
                    acodec='copy'
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            self.logger.log_info(f"Видео обрезано до {duration_seconds} секунд")
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при обрезке видео: {e}")
            return video_path  # Возвращаем исходное видео в случае ошибки
    
    def _add_intro(self, video_path: str, intro_path: str) -> Optional[str]:
        """
        Добавление заставки в начало видео.
        
        Args:
            video_path: Путь к основному видео
            intro_path: Путь к заставке
        
        Returns:
            Путь к видео с заставкой
        """
        try:
            output_path = self.workspace_path / "video_with_intro.mp4"
            
            # Создание списка файлов для concat (сначала интро, потом основное видео)
            concat_list_path = self.workspace_path / "concat_list_intro.txt"
            with open(concat_list_path, 'w') as f:
                f.write(f"file '{os.path.abspath(intro_path)}'\n")
                f.write(f"file '{os.path.abspath(video_path)}'\n")
            
            # Склейка
            (
                ffmpeg
                .input(str(concat_list_path), format='concat', safe=0)
                .output(
                    str(output_path),
                    vcodec='copy',
                    acodec='copy'
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            # Удаление временного файла
            concat_list_path.unlink()
            
            self.logger.log_info("Заставка добавлена")
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при добавлении заставки: {e}")
            return video_path  # Возвращаем исходное видео в случае ошибки
