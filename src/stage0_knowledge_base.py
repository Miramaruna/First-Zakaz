"""
Этап 0: База знаний.
Чтение папки reference_images/ и формирование стиля для промтов.
"""

import os
from pathlib import Path
from typing import List, Dict
from PIL import Image


class KnowledgeBase:
    """Класс для работы с базой знаний (референсными изображениями)."""
    
    def __init__(self, reference_dir: str = "reference_images/"):
        """
        Инициализация базы знаний.
        
        Args:
            reference_dir: Путь к директории с референсными изображениями
        """
        self.reference_dir = Path(reference_dir)
        self.images_data: List[Dict] = []
        self.style_description: str = ""
    
    def load_references(self) -> bool:
        """
        Загрузка референсных изображений и их описаний.
        
        Returns:
            True если загрузка успешна, False в противном случае
        """
        if not self.reference_dir.exists():
            print(f"⚠️  Директория {self.reference_dir} не существует. Создаю её...")
            self.reference_dir.mkdir(parents=True, exist_ok=True)
            return False
        
        # Поддерживаемые форматы изображений
        image_extensions = {'.jpg', '.jpeg', '.png', '.webp', '.bmp'}
        
        # Поиск всех изображений
        image_files = []
        for ext in image_extensions:
            image_files.extend(self.reference_dir.glob(f"*{ext}"))
            image_files.extend(self.reference_dir.glob(f"*{ext.upper()}"))
        
        if not image_files:
            print(f"⚠️  В директории {self.reference_dir} не найдено изображений.")
            return False
        
        # Загрузка данных о каждом изображении
        for img_path in image_files:
            img_data = self._load_image_data(img_path)
            if img_data:
                self.images_data.append(img_data)
        
        # Формирование описания стиля
        self._generate_style_description()
        
        print(f"✅ Загружено {len(self.images_data)} референсных изображений.")
        return len(self.images_data) > 0
    
    def _load_image_data(self, img_path: Path) -> Dict:
        """
        Загрузка данных об изображении и его описания.
        
        Args:
            img_path: Путь к изображению
            
        Returns:
            Словарь с данными об изображении
        """
        # Поиск соответствующего текстового файла
        txt_paths = [
            img_path.with_suffix('.txt'),
            img_path.parent / f"{img_path.stem}.txt",
            img_path.parent / f"img_{img_path.stem}.txt"
        ]
        
        description = ""
        for txt_path in txt_paths:
            if txt_path.exists():
                try:
                    with open(txt_path, 'r', encoding='utf-8') as f:
                        description = f.read().strip()
                    break
                except Exception as e:
                    print(f"⚠️  Ошибка чтения {txt_path}: {e}")
        
        # Получение информации об изображении
        try:
            with Image.open(img_path) as img:
                width, height = img.size
                format_name = img.format
        except Exception as e:
            print(f"⚠️  Ошибка открытия изображения {img_path}: {e}")
            return None
        
        return {
            'path': str(img_path),
            'name': img_path.name,
            'description': description,
            'width': width,
            'height': height,
            'format': format_name
        }
    
    def _generate_style_description(self):
        """Формирование общего описания стиля на основе всех описаний."""
        if not self.images_data:
            self.style_description = ""
            return
        
        # Собираем все позитивные и негативные описания
        positive_aspects = []
        negative_aspects = []
        
        for img_data in self.images_data:
            desc = img_data.get('description', '').strip()
            if not desc:
                continue
            
            # Простая эвристика: если описание содержит слова "не нравится", "плохо" и т.д.
            # то это негативное описание
            negative_keywords = ['не нравится', 'не нравится', 'плохо', 'избегать', 'не использовать']
            is_negative = any(keyword in desc.lower() for keyword in negative_keywords)
            
            if is_negative:
                negative_aspects.append(desc)
            else:
                positive_aspects.append(desc)
        
        # Формируем итоговое описание
        style_parts = []
        
        if positive_aspects:
            style_parts.append("Положительные аспекты стиля:")
            style_parts.extend([f"  - {asp}" for asp in positive_aspects])
        
        if negative_aspects:
            style_parts.append("\nАспекты, которых следует избегать:")
            style_parts.extend([f"  - {asp}" for asp in negative_aspects])
        
        self.style_description = "\n".join(style_parts)
    
    def get_style_description(self) -> str:
        """
        Получение описания стиля.
        
        Returns:
            Текст описания стиля
        """
        return self.style_description
    
    def get_references_summary(self) -> str:
        """
        Получение краткого описания загруженных референсов.
        
        Returns:
            Текст с описанием
        """
        if not self.images_data:
            return "База знаний пуста."
        
        summary = f"База знаний содержит {len(self.images_data)} изображений:\n"
        for i, img_data in enumerate(self.images_data, 1):
            summary += f"\n{i}. {img_data['name']}"
            if img_data['description']:
                desc_preview = img_data['description'][:100]
                if len(img_data['description']) > 100:
                    desc_preview += "..."
                summary += f"\n   Описание: {desc_preview}"
            summary += f"\n   Размер: {img_data['width']}x{img_data['height']}"
        
        return summary
    
    def get_all_descriptions(self) -> List[str]:
        """
        Получение всех описаний изображений.
        
        Returns:
            Список описаний
        """
        return [img_data.get('description', '') for img_data in self.images_data if img_data.get('description')]
