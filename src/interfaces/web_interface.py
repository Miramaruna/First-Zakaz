"""
Веб-интерфейс для работы с pipeline.
Использует Flask для создания локального веб-сервера.
"""

from flask import Flask, render_template, request, jsonify, send_file, session
from flask_cors import CORS
import os
from pathlib import Path
from typing import Optional, Dict
import secrets

from src.config_manager import get_config
from src.logger import get_logger
from src.pipeline_controller import PipelineController
from src.stage0_knowledge_base import KnowledgeBase
from src.stage8_scheduler import TaskScheduler


class WebInterface:
    """Класс для веб-интерфейса."""
    
    def __init__(self):
        """Инициализация веб-интерфейса."""
        self.config = get_config()
        self.logger = get_logger()
        self.pipeline = PipelineController()
        self.knowledge_base = KnowledgeBase()
        self.scheduler = TaskScheduler()
        
        self.app = Flask(__name__, 
                        template_folder='templates',
                        static_folder='static')
        self.app.secret_key = secrets.token_hex(16)
        CORS(self.app)
        
        self._setup_routes()
    
    def _setup_routes(self):
        """Настройка маршрутов Flask."""
        
        @self.app.route('/')
        def index():
            """Главная страница."""
            return render_template('index.html')
        
        @self.app.route('/api/status', methods=['GET'])
        def get_status():
            """Получение статуса системы."""
            return jsonify({
                'status': 'running',
                'api_configured': bool(self.config.get_api_key('gemini')),
                'knowledge_base_count': len(self.knowledge_base.images_data) if self.knowledge_base.load_references() else 0
            })
        
        @self.app.route('/api/knowledge-base', methods=['GET'])
        def get_knowledge_base():
            """Получение информации о базе знаний."""
            if self.knowledge_base.load_references():
                return jsonify({
                    'count': len(self.knowledge_base.images_data),
                    'summary': self.knowledge_base.get_references_summary(),
                    'style': self.knowledge_base.get_style_description()
                })
            return jsonify({'count': 0, 'summary': '', 'style': ''})
        
        @self.app.route('/api/pipeline/start', methods=['POST'])
        def start_pipeline():
            """Запуск pipeline."""
            data = request.json
            user_prompt = data.get('user_prompt', '')
            animation_prompt = data.get('animation_prompt', user_prompt)
            duration_minutes = int(data.get('duration_minutes', 180))
            
            try:
                result = self.pipeline.run_full_pipeline(
                    user_prompt=user_prompt,
                    animation_prompt=animation_prompt,
                    duration_minutes=duration_minutes,
                    auto_confirm=False
                )
                
                return jsonify({
                    'success': True,
                    'result_path': result
                })
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/tasks', methods=['GET'])
        def get_tasks():
            """Получение списка задач."""
            status = request.args.get('status')
            tasks = self.scheduler.get_tasks(status=status)
            return jsonify(tasks)
        
        @self.app.route('/api/tasks', methods=['POST'])
        def create_task():
            """Создание задачи."""
            data = request.json
            task_id = self.scheduler.add_task(data)
            return jsonify({'success': True, 'task_id': task_id})
        
        @self.app.route('/api/tasks/<task_id>', methods=['DELETE'])
        def cancel_task(task_id):
            """Отмена задачи."""
            success = self.scheduler.cancel_task(task_id)
            return jsonify({'success': success})
        
        @self.app.route('/api/logs', methods=['GET'])
        def get_logs():
            """Получение последних логов."""
            log_dir = self.config.get_path('logs')
            log_files = sorted(log_dir.glob('*.txt'), reverse=True)
            
            if not log_files:
                return jsonify({'logs': []})
            
            # Чтение последних строк из последнего лог-файла
            lines = []
            try:
                with open(log_files[0], 'r', encoding='utf-8') as f:
                    lines = f.readlines()[-100:]  # Последние 100 строк
            except:
                pass
            
            return jsonify({'logs': lines})
    
    def run(self, host: str = None, port: int = None, debug: bool = False):
        """
        Запуск веб-сервера.
        
        Args:
            host: Хост для сервера (по умолчанию из конфига)
            port: Порт для сервера (по умолчанию из конфига)
            debug: Режим отладки
        """
        host = host or self.config.get('web.host', 'localhost')
        port = port or self.config.get('web.port', 5000)
        
        self.logger.log_info(f"Запуск веб-сервера на {host}:{port}")
        
        # Создание директорий для шаблонов и статики, если их нет
        templates_dir = Path('templates')
        static_dir = Path('static')
        templates_dir.mkdir(exist_ok=True)
        static_dir.mkdir(exist_ok=True)
        
        # Создание базового HTML шаблона, если его нет
        if not (templates_dir / 'index.html').exists():
            self._create_default_template()
        
        self.app.run(host=host, port=port, debug=debug)
    
    def _create_default_template(self):
        """Создание базового HTML шаблона."""
        html_content = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Генератор видео с AI</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
        }
        .form-group {
            margin: 20px 0;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
        }
        input, textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 14px;
        }
        textarea {
            min-height: 100px;
        }
        button {
            background: #007bff;
            color: white;
            padding: 10px 20px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
        }
        button:hover {
            background: #0056b3;
        }
        .status {
            margin: 20px 0;
            padding: 15px;
            border-radius: 5px;
        }
        .status.success {
            background: #d4edda;
            color: #155724;
        }
        .status.error {
            background: #f8d7da;
            color: #721c24;
        }
        .logs {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            max-height: 400px;
            overflow-y: auto;
            font-family: monospace;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎬 Генератор видео с AI</h1>
        
        <div id="status"></div>
        
        <form id="pipelineForm">
            <div class="form-group">
                <label>Промпт для изображения:</label>
                <textarea id="userPrompt" required></textarea>
            </div>
            
            <div class="form-group">
                <label>Промпт для анимации:</label>
                <textarea id="animationPrompt"></textarea>
            </div>
            
            <div class="form-group">
                <label>Длительность (минуты, 180-1560):</label>
                <input type="number" id="durationMinutes" value="180" min="180" max="1560" required>
            </div>
            
            <button type="submit">🚀 Запустить Pipeline</button>
        </form>
        
        <h2>Логи выполнения</h2>
        <div class="logs" id="logs"></div>
    </div>
    
    <script>
        // Простой JavaScript для взаимодействия с API
        document.getElementById('pipelineForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const userPrompt = document.getElementById('userPrompt').value;
            const animationPrompt = document.getElementById('animationPrompt').value || userPrompt;
            const durationMinutes = parseInt(document.getElementById('durationMinutes').value);
            
            const statusDiv = document.getElementById('status');
            statusDiv.innerHTML = '<div class="status">Запуск pipeline...</div>';
            
            try {
                const response = await fetch('/api/pipeline/start', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        user_prompt: userPrompt,
                        animation_prompt: animationPrompt,
                        duration_minutes: durationMinutes
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    statusDiv.innerHTML = `<div class="status success">✅ Pipeline завершен! Результат: ${data.result_path}</div>`;
                } else {
                    statusDiv.innerHTML = `<div class="status error">❌ Ошибка: ${data.error}</div>`;
                }
            } catch (error) {
                statusDiv.innerHTML = `<div class="status error">❌ Ошибка: ${error.message}</div>`;
            }
        });
        
        // Обновление логов
        async function updateLogs() {
            try {
                const response = await fetch('/api/logs');
                const data = await response.json();
                document.getElementById('logs').innerHTML = data.logs.join('<br>');
            } catch (error) {
                console.error('Ошибка получения логов:', error);
            }
        }
        
        setInterval(updateLogs, 5000); // Обновление каждые 5 секунд
        updateLogs();
    </script>
</body>
</html>"""
        
        templates_dir = Path('templates')
        templates_dir.mkdir(exist_ok=True)
        
        with open(templates_dir / 'index.html', 'w', encoding='utf-8') as f:
            f.write(html_content)
