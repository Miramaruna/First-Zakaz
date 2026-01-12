"""
CLI интерфейс для работы с pipeline.
Использует questionary для интерактивного меню.
"""

import questionary
from typing import Optional, List, Dict
from pathlib import Path

from src.config_manager import get_config
from src.logger import get_logger
from src.pipeline_controller import PipelineController
from src.stage0_knowledge_base import KnowledgeBase
from src.stage8_scheduler import TaskScheduler
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn


class CLIInterface:
    """Класс для CLI интерфейса."""
    
    def __init__(self):
        """Инициализация CLI интерфейса."""
        self.config = get_config()
        self.logger = get_logger()
        self.console = Console()
        self.pipeline = PipelineController()
        self.knowledge_base = KnowledgeBase()
        self.scheduler = TaskScheduler()
    
    def run(self):
        """Запуск CLI интерфейса."""
        self.console.print(Panel.fit(
            "[bold cyan]Генератор видео с AI[/bold cyan]\n"
            "[dim]Автоматизированный конвейер создания видеороликов[/dim]",
            border_style="cyan"
        ))
        
        while True:
            choice = questionary.select(
                "Выберите действие:",
                choices=[
                    "🚀 Запустить полный pipeline",
                    "📚 Просмотреть базу знаний",
                    "📅 Планировщик задач",
                    "📊 История задач",
                    "⚙️  Настройки",
                    "❌ Выход"
                ]
            ).ask()
            
            if choice is None or choice == "❌ Выход":
                self.console.print("\n[bold yellow]До свидания![/bold yellow]")
                break
            
            elif choice == "🚀 Запустить полный pipeline":
                self._run_full_pipeline()
            
            elif choice == "📚 Просмотреть базу знаний":
                self._show_knowledge_base()
            
            elif choice == "📅 Планировщик задач":
                self._scheduler_menu()
            
            elif choice == "📊 История задач":
                self._show_task_history()
            
            elif choice == "⚙️  Настройки":
                self._settings_menu()
    
    def _run_full_pipeline(self):
        """Запуск полного pipeline через CLI."""
        self.console.print("\n[bold cyan]Запуск полного pipeline[/bold cyan]\n")
        
        # Ввод промпта пользователя
        user_prompt = questionary.text(
            "Введите промпт для генерации изображения:",
            validate=lambda text: len(text) > 0 or "Промпт не может быть пустым"
        ).ask()
        
        if not user_prompt:
            return
        
        # Ввод промпта для анимации
        animation_prompt = questionary.text(
            "Введите промпт для анимации (или Enter для использования того же):",
            default=user_prompt
        ).ask() or user_prompt
        
        # Длительность длинного видео
        duration_minutes = questionary.text(
            "Длительность длинного видео в минутах (180-1560, по умолчанию 180):",
            default="180",
            validate=lambda text: text.isdigit() and 180 <= int(text) <= 1560 or "Введите число от 180 до 1560"
        ).ask()
        
        duration_minutes = int(duration_minutes) if duration_minutes else 180
        
        # Вопрос об аудио
        add_audio = questionary.confirm("Добавить аудиодорожки?").ask()
        audio_tracks = []
        
        if add_audio:
            while True:
                audio_path = questionary.path(
                    "Путь к аудиофайлу (или Enter для завершения):",
                    only_files=True
                ).ask()
                
                if not audio_path:
                    break
                
                if not Path(audio_path).exists():
                    self.console.print(f"[red]Файл не найден: {audio_path}[/red]")
                    continue
                
                volume = questionary.text(
                    f"Громкость для {Path(audio_path).name} (0-100):",
                    default="80",
                    validate=lambda text: text.isdigit() and 0 <= int(text) <= 100
                ).ask()
                
                audio_tracks.append({
                    'path': audio_path,
                    'volume': int(volume) / 100.0
                })
        
        # Подтверждение запуска
        confirm = questionary.confirm(
            f"\nНачать создание видео?\n"
            f"Промпт: {user_prompt}\n"
            f"Длительность: {duration_minutes} минут",
            default=True
        ).ask()
        
        if not confirm:
            return
        
        # Запуск pipeline
        self.console.print("\n[bold green]Запуск pipeline...[/bold green]\n")
        
        try:
            result = self.pipeline.run_full_pipeline(
                user_prompt=user_prompt,
                animation_prompt=animation_prompt,
                duration_minutes=duration_minutes,
                audio_tracks=audio_tracks if audio_tracks else None,
                auto_confirm=False  # В CLI нужно подтверждение на каждом этапе
            )
            
            if result:
                self.console.print(f"\n[bold green]✅ Pipeline завершен успешно![/bold green]")
                self.console.print(f"[dim]Результат: {result}[/dim]\n")
            else:
                self.console.print("\n[bold red]❌ Pipeline завершился с ошибками[/bold red]\n")
        
        except KeyboardInterrupt:
            self.console.print("\n[bold yellow]Pipeline прерван пользователем[/bold yellow]\n")
        except Exception as e:
            self.console.print(f"\n[bold red]Ошибка: {e}[/bold red]\n")
    
    def _show_knowledge_base(self):
        """Просмотр базы знаний."""
        self.console.print("\n[bold cyan]База знаний[/bold cyan]\n")
        
        if self.knowledge_base.load_references():
            summary = self.knowledge_base.get_references_summary()
            self.console.print(Panel(summary, border_style="cyan"))
            
            style_desc = self.knowledge_base.get_style_description()
            if style_desc:
                self.console.print("\n[bold]Описание стиля:[/bold]")
                self.console.print(Panel(style_desc, border_style="green"))
        else:
            self.console.print("[yellow]База знаний пуста. Добавьте изображения в reference_images/[/yellow]")
        
        questionary.press_any_key_to_continue().ask()
    
    def _scheduler_menu(self):
        """Меню планировщика задач."""
        choice = questionary.select(
            "Планировщик задач:",
            choices=[
                "➕ Добавить задачу",
                "📋 Список задач",
                "❌ Отменить задачу",
                "⬅️  Назад"
            ]
        ).ask()
        
        if choice == "➕ Добавить задачу":
            self._add_scheduled_task()
        elif choice == "📋 Список задач":
            self._list_scheduled_tasks()
        elif choice == "❌ Отменить задачу":
            self._cancel_scheduled_task()
    
    def _add_scheduled_task(self):
        """Добавление задачи в планировщик."""
        user_prompt = questionary.text("Промпт для изображения:").ask()
        if not user_prompt:
            return
        
        animation_prompt = questionary.text("Промпт для анимации:", default=user_prompt).ask() or user_prompt
        
        duration_minutes = questionary.text("Длительность (минуты):", default="180").ask()
        
        scheduled_date = questionary.text("Дата выполнения (YYYY-MM-DD):").ask()
        scheduled_time = questionary.text("Время выполнения (HH:MM):").ask()
        
        try:
            from datetime import datetime
            scheduled_datetime = datetime.strptime(f"{scheduled_date} {scheduled_time}", "%Y-%m-%d %H:%M")
            
            task_id = self.scheduler.add_task({
                'scheduled_time': scheduled_datetime.isoformat(),
                'user_prompt': user_prompt,
                'animation_prompt': animation_prompt,
                'duration_minutes': int(duration_minutes) if duration_minutes else 180
            })
            
            self.console.print(f"\n[green]✅ Задача добавлена: {task_id}[/green]\n")
        
        except Exception as e:
            self.console.print(f"\n[red]❌ Ошибка: {e}[/red]\n")
    
    def _list_scheduled_tasks(self):
        """Список запланированных задач."""
        tasks = self.scheduler.get_tasks()
        
        if not tasks:
            self.console.print("[yellow]Нет запланированных задач[/yellow]\n")
            return
        
        table = Table(title="Запланированные задачи")
        table.add_column("ID", style="cyan")
        table.add_column("Время", style="green")
        table.add_column("Статус", style="yellow")
        table.add_column("Промпт", style="dim")
        
        for task in tasks[:10]:  # Показываем первые 10
            table.add_row(
                task['id'][:8],
                task.get('scheduled_time', 'N/A')[:16],
                task.get('status', 'pending'),
                task.get('user_prompt', '')[:50]
            )
        
        self.console.print(table)
        questionary.press_any_key_to_continue().ask()
    
    def _cancel_scheduled_task(self):
        """Отмена запланированной задачи."""
        tasks = [t for t in self.scheduler.get_tasks() if t.get('status') == 'pending']
        
        if not tasks:
            self.console.print("[yellow]Нет активных задач для отмены[/yellow]\n")
            return
        
        task_choices = [f"{t['id']} - {t.get('scheduled_time', 'N/A')}" for t in tasks]
        selected = questionary.select("Выберите задачу для отмены:", choices=task_choices).ask()
        
        if selected:
            task_id = selected.split(' - ')[0]
            if self.scheduler.cancel_task(task_id):
                self.console.print(f"\n[green]✅ Задача отменена[/green]\n")
    
    def _show_task_history(self):
        """Просмотр истории задач."""
        tasks = self.scheduler.get_tasks()
        
        if not tasks:
            self.console.print("[yellow]История задач пуста[/yellow]\n")
            return
        
        table = Table(title="История задач")
        table.add_column("ID", style="cyan")
        table.add_column("Время", style="green")
        table.add_column("Статус", style="yellow")
        table.add_column("Результат", style="dim")
        
        for task in tasks[-20:]:  # Последние 20 задач
            status = task.get('status', 'pending')
            status_color = {
                'completed': 'green',
                'failed': 'red',
                'running': 'yellow',
                'pending': 'cyan',
                'cancelled': 'dim'
            }.get(status, 'white')
            
            table.add_row(
                task['id'][:8],
                task.get('scheduled_time', 'N/A')[:16] if 'scheduled_time' in task else task.get('created_at', 'N/A')[:16],
                f"[{status_color}]{status}[/{status_color}]",
                task.get('result_path', 'N/A')[:50] if task.get('result_path') else 'N/A'
            )
        
        self.console.print(table)
        questionary.press_any_key_to_continue().ask()
    
    def _settings_menu(self):
        """Меню настроек."""
        self.console.print("\n[bold cyan]Настройки[/bold cyan]\n")
        
        table = Table()
        table.add_column("Параметр", style="cyan")
        table.add_column("Значение", style="green")
        
        table.add_row("API ключ Gemini", "✓ Настроен" if self.config.get_api_key('gemini') else "✗ Не настроен")
        table.add_row("Путь к базе знаний", str(self.config.get_path('reference_images')))
        table.add_row("Путь к рабочей директории", str(self.config.get_path('workspace')))
        table.add_row("Путь к публикациям", str(self.config.get_path('publish')))
        
        self.console.print(table)
        questionary.press_any_key_to_continue().ask()
