"""
GUI интерфейс для работы с pipeline.
Использует tkinter для создания нативного оконного приложения.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, filedialog, messagebox
from pathlib import Path
from typing import Optional
import threading

from src.config_manager import get_config
from src.logger import get_logger
from src.pipeline_controller import PipelineController
from src.stage0_knowledge_base import KnowledgeBase
from src.stage8_scheduler import TaskScheduler


class GUIInterface:
    """Класс для GUI интерфейса на tkinter."""
    
    def __init__(self):
        """Инициализация GUI интерфейса."""
        self.config = get_config()
        self.logger = get_logger()
        self.pipeline = PipelineController()
        self.knowledge_base = KnowledgeBase()
        self.scheduler = TaskScheduler()
        
        self.root = tk.Tk()
        self.root.title("Генератор видео с AI")
        self.root.geometry("900x700")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Настройка пользовательского интерфейса."""
        # Создание вкладок
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Вкладка: Основной pipeline
        pipeline_frame = ttk.Frame(notebook)
        notebook.add(pipeline_frame, text="🚀 Pipeline")
        self._create_pipeline_tab(pipeline_frame)
        
        # Вкладка: База знаний
        kb_frame = ttk.Frame(notebook)
        notebook.add(kb_frame, text="📚 База знаний")
        self._create_knowledge_base_tab(kb_frame)
        
        # Вкладка: Планировщик
        scheduler_frame = ttk.Frame(notebook)
        notebook.add(scheduler_frame, text="📅 Планировщик")
        self._create_scheduler_tab(scheduler_frame)
        
        # Вкладка: Логи
        logs_frame = ttk.Frame(notebook)
        notebook.add(logs_frame, text="📊 Логи")
        self._create_logs_tab(logs_frame)
    
    def _create_pipeline_tab(self, parent):
        """Создание вкладки pipeline."""
        # Промпт для изображения
        ttk.Label(parent, text="Промпт для изображения:").pack(pady=5, anchor=tk.W, padx=10)
        self.user_prompt_text = scrolledtext.ScrolledText(parent, height=3, width=80)
        self.user_prompt_text.pack(padx=10, pady=5, fill=tk.X)
        
        # Промпт для анимации
        ttk.Label(parent, text="Промпт для анимации:").pack(pady=5, anchor=tk.W, padx=10)
        self.animation_prompt_text = scrolledtext.ScrolledText(parent, height=3, width=80)
        self.animation_prompt_text.pack(padx=10, pady=5, fill=tk.X)
        
        # Длительность
        duration_frame = ttk.Frame(parent)
        duration_frame.pack(padx=10, pady=5, fill=tk.X)
        ttk.Label(duration_frame, text="Длительность (минуты, 180-1560):").pack(side=tk.LEFT)
        self.duration_var = tk.StringVar(value="180")
        ttk.Spinbox(duration_frame, from_=180, to=1560, textvariable=self.duration_var, width=10).pack(side=tk.LEFT, padx=10)
        
        # Кнопка запуска
        self.run_button = ttk.Button(parent, text="🚀 Запустить Pipeline", command=self._run_pipeline_threaded)
        self.run_button.pack(pady=20)
        
        # Статус
        self.status_label = ttk.Label(parent, text="Готов к запуску", foreground="green")
        self.status_label.pack(pady=5)
        
        # Прогресс
        self.progress = ttk.Progressbar(parent, mode='indeterminate')
        self.progress.pack(padx=10, pady=5, fill=tk.X)
    
    def _create_knowledge_base_tab(self, parent):
        """Создание вкладки базы знаний."""
        # Информация о базе знаний
        self.kb_info_text = scrolledtext.ScrolledText(parent, height=20, width=80)
        self.kb_info_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # Кнопка обновления
        ttk.Button(parent, text="🔄 Обновить", command=self._update_knowledge_base).pack(pady=5)
        
        self._update_knowledge_base()
    
    def _create_scheduler_tab(self, parent):
        """Создание вкладки планировщика."""
        # Список задач
        ttk.Label(parent, text="Запланированные задачи:").pack(pady=5, anchor=tk.W, padx=10)
        
        # Таблица задач (упрощенная версия с Listbox)
        task_frame = ttk.Frame(parent)
        task_frame.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(task_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.task_listbox = tk.Listbox(task_frame, yscrollcommand=scrollbar.set)
        self.task_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.task_listbox.yview)
        
        # Кнопки
        button_frame = ttk.Frame(parent)
        button_frame.pack(pady=10)
        
        ttk.Button(button_frame, text="➕ Добавить задачу", command=self._add_task_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔄 Обновить", command=self._update_task_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="❌ Отменить", command=self._cancel_selected_task).pack(side=tk.LEFT, padx=5)
        
        self._update_task_list()
    
    def _create_logs_tab(self, parent):
        """Создание вкладки логов."""
        self.logs_text = scrolledtext.ScrolledText(parent, height=30, width=80, font=('Courier', 9))
        self.logs_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # Кнопка обновления
        ttk.Button(parent, text="🔄 Обновить логи", command=self._update_logs).pack(pady=5)
        
        self._update_logs()
    
    def _run_pipeline_threaded(self):
        """Запуск pipeline в отдельном потоке."""
        user_prompt = self.user_prompt_text.get("1.0", tk.END).strip()
        
        if not user_prompt:
            messagebox.showerror("Ошибка", "Введите промпт для изображения!")
            return
        
        animation_prompt = self.animation_prompt_text.get("1.0", tk.END).strip() or user_prompt
        duration_minutes = int(self.duration_var.get())
        
        self.run_button.config(state=tk.DISABLED)
        self.status_label.config(text="Выполнение pipeline...", foreground="blue")
        self.progress.start()
        
        def run():
            try:
                result = self.pipeline.run_full_pipeline(
                    user_prompt=user_prompt,
                    animation_prompt=animation_prompt,
                    duration_minutes=duration_minutes,
                    auto_confirm=False
                )
                
                self.root.after(0, lambda: self._pipeline_finished(result, None))
            except Exception as e:
                self.root.after(0, lambda: self._pipeline_finished(None, str(e)))
        
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
    
    def _pipeline_finished(self, result: Optional[str], error: Optional[str]):
        """Обработка завершения pipeline."""
        self.run_button.config(state=tk.NORMAL)
        self.progress.stop()
        
        if error:
            self.status_label.config(text=f"❌ Ошибка: {error}", foreground="red")
            messagebox.showerror("Ошибка", f"Pipeline завершился с ошибкой:\n{error}")
        elif result:
            self.status_label.config(text=f"✅ Pipeline завершен! Результат: {result}", foreground="green")
            messagebox.showinfo("Успех", f"Pipeline завершен успешно!\nРезультат: {result}")
        else:
            self.status_label.config(text="❌ Pipeline завершился без результата", foreground="red")
    
    def _update_knowledge_base(self):
        """Обновление информации о базе знаний."""
        self.kb_info_text.delete("1.0", tk.END)
        
        if self.knowledge_base.load_references():
            summary = self.knowledge_base.get_references_summary()
            style = self.knowledge_base.get_style_description()
            
            self.kb_info_text.insert(tk.END, summary)
            if style:
                self.kb_info_text.insert(tk.END, "\n\n=== ОПИСАНИЕ СТИЛЯ ===\n\n")
                self.kb_info_text.insert(tk.END, style)
        else:
            self.kb_info_text.insert(tk.END, "База знаний пуста. Добавьте изображения в reference_images/")
    
    def _update_task_list(self):
        """Обновление списка задач."""
        self.task_listbox.delete(0, tk.END)
        
        tasks = self.scheduler.get_tasks()
        for task in tasks[:20]:  # Первые 20 задач
            task_str = f"{task['id'][:8]} - {task.get('scheduled_time', 'N/A')[:16]} - {task.get('status', 'pending')}"
            self.task_listbox.insert(tk.END, task_str)
    
    def _add_task_dialog(self):
        """Диалог добавления задачи."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить задачу")
        dialog.geometry("500x400")
        
        ttk.Label(dialog, text="Промпт для изображения:").pack(pady=5, padx=10, anchor=tk.W)
        prompt_entry = scrolledtext.ScrolledText(dialog, height=3)
        prompt_entry.pack(padx=10, pady=5, fill=tk.X)
        
        ttk.Label(dialog, text="Дата выполнения (YYYY-MM-DD):").pack(pady=5, padx=10, anchor=tk.W)
        date_entry = ttk.Entry(dialog)
        date_entry.pack(padx=10, pady=5, fill=tk.X)
        
        ttk.Label(dialog, text="Время выполнения (HH:MM):").pack(pady=5, padx=10, anchor=tk.W)
        time_entry = ttk.Entry(dialog)
        time_entry.pack(padx=10, pady=5, fill=tk.X)
        
        def save_task():
            try:
                from datetime import datetime
                scheduled_datetime = datetime.strptime(f"{date_entry.get()} {time_entry.get()}", "%Y-%m-%d %H:%M")
                
                task_id = self.scheduler.add_task({
                    'scheduled_time': scheduled_datetime.isoformat(),
                    'user_prompt': prompt_entry.get("1.0", tk.END).strip(),
                    'duration_minutes': 180
                })
                
                messagebox.showinfo("Успех", f"Задача добавлена: {task_id}")
                dialog.destroy()
                self._update_task_list()
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось добавить задачу: {e}")
        
        ttk.Button(dialog, text="Сохранить", command=save_task).pack(pady=20)
    
    def _cancel_selected_task(self):
        """Отмена выбранной задачи."""
        selection = self.task_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите задачу для отмены")
            return
        
        task_str = self.task_listbox.get(selection[0])
        task_id = task_str.split(' - ')[0]
        
        if self.scheduler.cancel_task(task_id):
            messagebox.showinfo("Успех", "Задача отменена")
            self._update_task_list()
        else:
            messagebox.showerror("Ошибка", "Не удалось отменить задачу")
    
    def _update_logs(self):
        """Обновление логов."""
        log_dir = self.config.get_path('logs')
        log_files = sorted(log_dir.glob('*.txt'), reverse=True)
        
        if not log_files:
            self.logs_text.delete("1.0", tk.END)
            self.logs_text.insert(tk.END, "Логи не найдены")
            return
        
        try:
            with open(log_files[0], 'r', encoding='utf-8') as f:
                lines = f.readlines()[-100:]  # Последние 100 строк
                self.logs_text.delete("1.0", tk.END)
                self.logs_text.insert(tk.END, ''.join(lines))
        except Exception as e:
            self.logs_text.delete("1.0", tk.END)
            self.logs_text.insert(tk.END, f"Ошибка чтения логов: {e}")
    
    def run(self):
        """Запуск GUI интерфейса."""
        self.logger.log_info("Запуск GUI интерфейса")
        self.root.mainloop()
