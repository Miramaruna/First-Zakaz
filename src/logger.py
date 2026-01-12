"""
Система логирования проекта.
Обеспечивает запись логов в файл и консоль с отметками времени и этапами.
"""

import sys
from pathlib import Path
from datetime import datetime
from typing import Optional
from loguru import logger


class PipelineLogger:
    """Класс для логирования процесса выполнения pipeline."""
    
    # Статусы выполнения
    STATUS_PENDING = "В ожидании"
    STATUS_RUNNING = "Выполняется"
    STATUS_SUCCESS = "Успешно"
    STATUS_ERROR = "Ошибка"
    
    def __init__(self, log_dir: str = "logs"):
        """
        Инициализация логгера.
        
        Args:
            log_dir: Директория для хранения логов
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Настройка loguru
        self._setup_logger()
        
        self.current_stage: Optional[str] = None
        self.stage_start_time: Optional[datetime] = None
    
    def _setup_logger(self):
        """Настройка loguru для записи в файл и консоль."""
        # Удаление стандартного обработчика
        logger.remove()
        
        # Формат логов с отметкой времени
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )
        
        # Запись в консоль
        logger.add(
            sys.stdout,
            format=log_format,
            level="INFO",
            colorize=True
        )
        
        # Запись в файл
        log_file = self.log_dir / f"log_{datetime.now().strftime('%Y%m%d')}.txt"
        logger.add(
            log_file,
            format=log_format,
            level="DEBUG",
            rotation="10 MB",
            retention="30 days",
            encoding="utf-8"
        )
    
    def start_stage(self, stage_name: str, description: str = ""):
        """
        Начало выполнения этапа.
        
        Args:
            stage_name: Название этапа
            description: Описание этапа
        """
        if self.current_stage:
            self.end_stage(self.STATUS_SUCCESS)
        
        self.current_stage = stage_name
        self.stage_start_time = datetime.now()
        
        message = f"[{self.STATUS_RUNNING}] Этап: {stage_name}"
        if description:
            message += f" - {description}"
        
        logger.info(f"{'='*60}")
        logger.info(message)
        logger.info(f"{'='*60}")
    
    def end_stage(self, status: str, message: str = ""):
        """
        Завершение выполнения этапа.
        
        Args:
            status: Статус завершения (STATUS_SUCCESS, STATUS_ERROR и т.д.)
            message: Дополнительное сообщение
        """
        if not self.current_stage:
            return
        
        duration = ""
        if self.stage_start_time:
            duration_seconds = (datetime.now() - self.stage_start_time).total_seconds()
            duration = f" (затрачено времени: {duration_seconds:.2f} сек)"
        
        log_message = f"[{status}] Этап '{self.current_stage}' завершен{duration}"
        if message:
            log_message += f" - {message}"
        
        if status == self.STATUS_ERROR:
            logger.error(log_message)
        else:
            logger.info(log_message)
        
        self.current_stage = None
        self.stage_start_time = None
    
    def log_info(self, message: str):
        """
        Запись информационного сообщения.
        
        Args:
            message: Текст сообщения
        """
        logger.info(message)
    
    def log_warning(self, message: str):
        """
        Запись предупреждения.
        
        Args:
            message: Текст предупреждения
        """
        logger.warning(message)
    
    def log_error(self, message: str, exception: Optional[Exception] = None):
        """
        Запись ошибки.
        
        Args:
            message: Текст ошибки
            exception: Исключение (если есть)
        """
        if exception:
            logger.exception(f"{message}: {exception}")
        else:
            logger.error(message)
    
    def log_progress(self, current: int, total: int, description: str = ""):
        """
        Запись прогресса выполнения.
        
        Args:
            current: Текущий шаг
            total: Всего шагов
            description: Описание шага
        """
        percentage = (current / total * 100) if total > 0 else 0
        message = f"Прогресс: {current}/{total} ({percentage:.1f}%)"
        if description:
            message += f" - {description}"
        logger.info(message)


# Глобальный экземпляр логгера
_pipeline_logger = None


def get_logger() -> PipelineLogger:
    """
    Получение глобального экземпляра логгера.
    
    Returns:
        PipelineLogger экземпляр
    """
    global _pipeline_logger
    if _pipeline_logger is None:
        from src.config_manager import get_config
        config = get_config()
        log_dir = config.get_path('logs')
        _pipeline_logger = PipelineLogger(str(log_dir))
    return _pipeline_logger
