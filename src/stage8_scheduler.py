"""
Этап 8: Планирование задач.
Календарь задач для автоматического создания контента на несколько дней вперед.
"""

import schedule
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
import json

from src.config_manager import get_config
from src.logger import get_logger


class TaskScheduler:
    """Класс для планирования задач создания контента."""
    
    def __init__(self):
        """Инициализация планировщика задач."""
        self.config = get_config()
        self.logger = get_logger()
        
        self.workspace_path = self.config.get_path('workspace')
        self.tasks_file = self.workspace_path / "scheduled_tasks.json"
        self.tasks: List[Dict] = []
        
        # Загрузка сохраненных задач
        self._load_tasks()
    
    def add_task(self, task_config: Dict) -> str:
        """
        Добавление задачи в расписание.
        
        Args:
            task_config: Конфигурация задачи с полями:
                        - scheduled_time: Время выполнения (datetime или строка)
                        - user_prompt: Промпт пользователя
                        - duration_minutes: Длительность длинного видео (опционально)
                        - и другие параметры
        
        Returns:
            ID созданной задачи
        """
        task_id = f"task_{int(time.time())}"
        
        task = {
            'id': task_id,
            'scheduled_time': task_config.get('scheduled_time'),
            'user_prompt': task_config.get('user_prompt', ''),
            'animation_prompt': task_config.get('animation_prompt', ''),
            'duration_minutes': task_config.get('duration_minutes', 180),
            'status': 'pending',
            'created_at': datetime.now().isoformat(),
            'config': task_config
        }
        
        self.tasks.append(task)
        self._save_tasks()
        
        # Планирование задачи
        self._schedule_task(task)
        
        self.logger.log_info(f"Задача добавлена: {task_id} на {task['scheduled_time']}")
        
        return task_id
    
    def _schedule_task(self, task: Dict):
        """
        Планирование задачи для выполнения.
        
        Args:
            task: Словарь с данными задачи
        """
        scheduled_time = task.get('scheduled_time')
        
        if isinstance(scheduled_time, str):
            scheduled_time = datetime.fromisoformat(scheduled_time)
        
        if not isinstance(scheduled_time, datetime):
            self.logger.log_error(f"Некорректное время для задачи {task['id']}")
            return
        
        # Формирование функции для выполнения
        def task_wrapper():
            self._execute_task(task)
        
        # Планирование задачи
        # Определение времени выполнения
        time_str = scheduled_time.strftime('%H:%M')
        
        # Если задача на сегодня - планируем на сегодня
        if scheduled_time.date() == datetime.now().date():
            schedule.every().day.at(time_str).do(task_wrapper)
        else:
            # Для будущих дат используем более сложную логику
            # Простой способ - проверять ежедневно, но запускать только в нужный день
            def check_and_run():
                if datetime.now().date() == scheduled_time.date() and datetime.now().hour == scheduled_time.hour and datetime.now().minute == scheduled_time.minute:
                    task_wrapper()
            
            schedule.every().day.at(time_str).do(check_and_run)
        
        self.logger.log_info(f"Задача {task['id']} запланирована на {schedule_time}")
    
    def _execute_task(self, task: Dict):
        """
        Выполнение запланированной задачи.
        
        Args:
            task: Словарь с данными задачи
        """
        task_id = task['id']
        self.logger.log_info(f"Выполнение запланированной задачи: {task_id}")
        
        # Обновление статуса
        task['status'] = 'running'
        task['started_at'] = datetime.now().isoformat()
        self._save_tasks()
        
        try:
            # Импорт pipeline для выполнения задачи
            from src.pipeline_controller import PipelineController
            
            pipeline = PipelineController()
            
            # Выполнение pipeline с параметрами из задачи
            result = pipeline.run_full_pipeline(
                user_prompt=task.get('user_prompt', ''),
                animation_prompt=task.get('animation_prompt', ''),
                duration_minutes=task.get('duration_minutes', 180),
                auto_confirm=True  # Автоматическое подтверждение для запланированных задач
            )
            
            # Обновление статуса
            if result:
                task['status'] = 'completed'
                task['completed_at'] = datetime.now().isoformat()
                task['result_path'] = result
            else:
                task['status'] = 'failed'
                task['failed_at'] = datetime.now().isoformat()
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при выполнении задачи {task_id}: {e}")
            task['status'] = 'failed'
            task['error'] = str(e)
            task['failed_at'] = datetime.now().isoformat()
        
        finally:
            self._save_tasks()
    
    def get_tasks(self, status: Optional[str] = None) -> List[Dict]:
        """
        Получение списка задач.
        
        Args:
            status: Опционально, фильтр по статусу ('pending', 'running', 'completed', 'failed')
        
        Returns:
            Список задач
        """
        if status:
            return [task for task in self.tasks if task.get('status') == status]
        return self.tasks
    
    def get_task(self, task_id: str) -> Optional[Dict]:
        """
        Получение задачи по ID.
        
        Args:
            task_id: ID задачи
        
        Returns:
            Словарь с данными задачи или None
        """
        for task in self.tasks:
            if task['id'] == task_id:
                return task
        return None
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Отмена задачи.
        
        Args:
            task_id: ID задачи
        
        Returns:
            True если задача отменена, False в противном случае
        """
        task = self.get_task(task_id)
        if not task:
            return False
        
        if task['status'] == 'running':
            self.logger.log_warning(f"Нельзя отменить выполняющуюся задачу: {task_id}")
            return False
        
        task['status'] = 'cancelled'
        task['cancelled_at'] = datetime.now().isoformat()
        self._save_tasks()
        
        self.logger.log_info(f"Задача отменена: {task_id}")
        return True
    
    def run_scheduler(self):
        """Запуск планировщика (блокирующий вызов)."""
        self.logger.log_info("Планировщик задач запущен")
        
        while True:
            schedule.run_pending()
            time.sleep(60)  # Проверка каждую минуту
    
    def _save_tasks(self):
        """Сохранение задач в файл."""
        try:
            with open(self.tasks_file, 'w', encoding='utf-8') as f:
                json.dump(self.tasks, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.logger.log_error(f"Ошибка при сохранении задач: {e}")
    
    def _load_tasks(self):
        """Загрузка задач из файла."""
        if not self.tasks_file.exists():
            self.tasks = []
            return
        
        try:
            with open(self.tasks_file, 'r', encoding='utf-8') as f:
                self.tasks = json.load(f)
            
            # Повторное планирование задач
            for task in self.tasks:
                if task.get('status') == 'pending':
                    scheduled_time = task.get('scheduled_time')
                    if isinstance(scheduled_time, str):
                        scheduled_time = datetime.fromisoformat(scheduled_time)
                    
                    if scheduled_time and scheduled_time > datetime.now():
                        self._schedule_task(task)
            
            self.logger.log_info(f"Загружено {len(self.tasks)} задач")
        
        except Exception as e:
            self.logger.log_error(f"Ошибка при загрузке задач: {e}")
            self.tasks = []
