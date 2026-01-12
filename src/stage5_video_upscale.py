"""
Этап 5: Апскейл видео до 4K.
Разбор видео на кадры, апскейл каждого кадра, сборка обратно в 4K видео.
"""

import os
import time
from pathlib import Path
from typing import Optional
import ffmpeg
from PIL import Image

from src.config_manager import get_config
from src.logger import get_logger
from src.stage2_image_upscale import ImageUpscaler


class VideoUpscaler:
    """Класс для апскейла видео до 4K."""
    
    def __init__(self):
        """Инициализация апскейлера видео."""
        self.config = get_config()
        self.logger = get_logger()
        
        self.workspace_path = self.config.get_path('workspace')
        self.frames_dir = self.workspace_path / "frames"
        self.upscaled_frames_dir = self.workspace_path / "upscaled_frames"
        self.target_width = self.config.get('generation.upscaled_resolution.width', 3840)
        self.target_height = self.config.get('generation.upscaled_resolution.height', 2160)
        self.fps = self.config.get('generation.video_fps', 60)
        
        self.frames_dir.mkdir(parents=True, exist_ok=True)
        self.upscaled_frames_dir.mkdir(parents=True, exist_ok=True)
        
        self.image_upscaler = ImageUpscaler()
    
    def upscale_video(self, video_path: str, audio_path: Optional[str] = None) -> Optional[str]:
        """
        Апскейл видео до 4K.
        
        Args:
            video_path: Путь к исходному видео
            audio_path: Опционально, путь к аудиодорожке (если нужна отдельная)
        
        Returns:
            Путь к апскейленному видео или None
        """
        if not os.path.exists(video_path):
            self.logger.log_error(f"Видео не найдено: {video_path}")
            return None
        
        self.logger.log_info(f"Апскейл видео до {self.target_width}x{self.target_height}...")
        
        try:
            # Шаг 1: Извлечение кадров
            self.logger.log_info("Шаг 1: Извлечение кадров из видео...")
            frames_count = self._extract_frames(video_path)
            
            if frames_count == 0:
                self.logger.log_error("Не удалось извлечь кадры")
                return None
            
            # Шаг 2: Апскейл каждого кадра
            self.logger.log_info(f"Шаг 2: Апскейл {frames_count} кадров...")
            upscaled_count = self._upscale_frames(frames_count)
            
            if upscaled_count == 0:
                self.logger.log_error("Не удалось апскейлить кадры")
                return None
            
            # Шаг 3: Сборка видео из кадров
            self.logger.log_info("Шаг 3: Сборка видео из кадров...")
            output_video_path = self._assemble_video(audio_path)
            
            if not output_video_path:
                self.logger.log_error("Не удалось собрать видео")
                return None
            
            # Шаг 4: Очистка временных кадров (опционально)
            self._cleanup_frames()
            
            self.logger.log_info(f"✅ Видео апскейлено: {output_video_path}")
            return output_video_path
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при апскейле видео: {e}")
            return None
    
    def _extract_frames(self, video_path: str) -> int:
        """
        Извлечение кадров из видео.
        
        Args:
            video_path: Путь к видео
        
        Returns:
            Количество извлеченных кадров
        """
        try:
            # Получение информации о видео
            probe = ffmpeg.probe(video_path)
            video_info = next(s for s in probe['streams'] if s['codec_type'] == 'video')
            fps = eval(video_info['r_frame_rate'])  # Например, "60/1" -> 60.0
            
            # Очистка директории кадров
            for file in self.frames_dir.glob("frame_*.png"):
                file.unlink()
            
            # Извлечение кадров
            output_pattern = str(self.frames_dir / "frame_%06d.png")
            
            (
                ffmpeg
                .input(video_path)
                .output(
                    output_pattern,
                    vcodec='png',
                    **{'qscale:v': 2}
                )
                .overwrite_output()
                .run(quiet=True)
            )
            
            # Подсчет кадров
            frames_count = len(list(self.frames_dir.glob("frame_*.png")))
            
            self.logger.log_info(f"Извлечено {frames_count} кадров")
            return frames_count
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при извлечении кадров: {e}")
            return 0
    
    def _upscale_frames(self, frames_count: int) -> int:
        """
        Апскейл всех кадров.
        
        Args:
            frames_count: Количество кадров
        
        Returns:
            Количество успешно апскейленных кадров
        """
        # Очистка директории апскейленных кадров
        for file in self.upscaled_frames_dir.glob("frame_*.png"):
            file.unlink()
        
        upscaled_count = 0
        
        # Апскейл каждого кадра
        for i in range(1, frames_count + 1):
            frame_filename = f"frame_{i:06d}.png"
            frame_path = self.frames_dir / frame_filename
            
            if not frame_path.exists():
                self.logger.log_warning(f"Кадр не найден: {frame_path}")
                continue
            
            # Апскейл кадра
            upscaled_path = self.image_upscaler.upscale_image(str(frame_path))
            
            if upscaled_path and os.path.exists(upscaled_path):
                # Перемещение в директорию апскейленных кадров
                target_path = self.upscaled_frames_dir / frame_filename
                import shutil
                shutil.move(upscaled_path, target_path)
                upscaled_count += 1
            
            # Прогресс каждые 10 кадров
            if i % 10 == 0:
                progress = (i / frames_count) * 100
                self.logger.log_info(f"Прогресс апскейла: {progress:.1f}% ({i}/{frames_count})")
        
        self.logger.log_info(f"Апскейлено {upscaled_count} из {frames_count} кадров")
        return upscaled_count
    
    def _assemble_video(self, audio_path: Optional[str] = None) -> Optional[str]:
        """
        Сборка видео из кадров.
        
        Args:
            audio_path: Опционально, путь к аудиодорожке
        
        Returns:
            Путь к собранному видео
        """
        try:
            # Поиск всех апскейленных кадров
            frames = sorted(self.upscaled_frames_dir.glob("frame_*.png"))
            
            if not frames:
                self.logger.log_error("Не найдено апскейленных кадров")
                return None
            
            # Путь для выходного видео
            output_path = self.workspace_path / f"upscaled_video_4k_{int(time.time())}.mp4"
            
            # Создание временного файла со списком кадров (для ffmpeg concat)
            frames_list_path = self.workspace_path / "frames_list.txt"
            with open(frames_list_path, 'w') as f:
                for frame in frames:
                    f.write(f"file '{frame.absolute()}'\n")
                    f.write(f"duration {1.0 / self.fps}\n")
                # Последний кадр нужно добавить дважды для корректной длительности
                f.write(f"file '{frames[-1].absolute()}'\n")
            
            # Создание входных потоков
            inputs = []
            
            # Видео из кадров
            video_input = ffmpeg.input(str(frames_list_path), format='concat', safe=0, r=self.fps)
            inputs.append(video_input)
            
            # Аудио (если есть)
            if audio_path and os.path.exists(audio_path):
                audio_input = ffmpeg.input(audio_path)
                inputs.append(audio_input)
                
                # Получение длительности видео для синхронизации аудио
                video_duration = len(frames) / self.fps
                
                # Обрезка/растягивание аудио до длительности видео
                audio_stream = audio_input.audio.filter('atrim', duration=video_duration)
                
                # Объединение
                output = ffmpeg.output(
                    video_input,
                    audio_stream,
                    str(output_path),
                    vcodec='libx264',
                    pix_fmt='yuv420p',
                    r=self.fps,
                    **{'crf': 18, 'preset': 'slow'}
                )
            else:
                # Только видео
                output = ffmpeg.output(
                    video_input,
                    str(output_path),
                    vcodec='libx264',
                    pix_fmt='yuv420p',
                    r=self.fps,
                    **{'crf': 18, 'preset': 'slow'}
                )
            
            ffmpeg.run(output, overwrite_output=True, quiet=True)
            
            # Удаление временного файла
            frames_list_path.unlink()
            
            return str(output_path)
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при сборке видео: {e}")
            return None
    
    def _cleanup_frames(self):
        """Очистка временных кадров (опционально, закомментировано для отладки)."""
        # Раскомментируйте для автоматической очистки:
        # for frame_dir in [self.frames_dir, self.upscaled_frames_dir]:
        #     for file in frame_dir.glob("*.png"):
        #         file.unlink()
        pass
