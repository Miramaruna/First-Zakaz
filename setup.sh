#!/bin/bash

# Скрипт установки для Ubuntu Server и macOS
# Запустите: bash setup.sh

set -e

# Определение ОС
OS="$(uname -s)"
case "$OS" in
  Linux)  OS_NAME="ubuntu" ;;
  Darwin) OS_NAME="macos" ;;
  *)      OS_NAME="unknown" ;;
esac

echo "=== Установка зависимостей для проекта генерации видео ==="
echo "Обнаруженная ОС: $OS_NAME"

# 1. Обновление системы и установка Homebrew (для macOS)
echo "[1/8] Обновление системы..."
if [ "$OS_NAME" == "ubuntu" ]; then
    sudo apt-get update
    sudo apt-get upgrade -y
elif [ "$OS_NAME" == "macos" ]; then
    brew update || /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    brew upgrade
fi

# 2. Установка Python 3.10+
echo "[2/8] Проверка и установка Python 3.10+..."
if ! command -v python3 &> /dev/null; then
    if [ "$OS_NAME" == "ubuntu" ]; then
        sudo apt-get install -y python3 python3-pip python3-venv
    elif [ "$OS_NAME" == "macos" ]; then
        brew install python@3.10 # Или более поздняя версия
    fi
else
    echo "Python 3 уже установлен: $(python3 --version)"
fi

# 3. Установка системных зависимостей (из config.yaml)
echo "[3/8] Установка системных зависимостей..."

# Чтение системных пакетов из config.yaml.template
SYSTEM_PACKAGES=""
if [ "$OS_NAME" == "ubuntu" ]; then
    SYSTEM_PACKAGES=$(grep -A 10 "ubuntu:" config.yaml.template | grep "^      - " | sed 's/      - //g' | tr '\n' ' ')
    echo "Установка Ubuntu пакетов: $SYSTEM_PACKAGES"
    sudo apt-get install -y $SYSTEM_PACKAGES
elif [ "$OS_NAME" == "macos" ]; then
    SYSTEM_PACKAGES=$(grep -A 10 "macos:" config.yaml.template | grep "^      - " | sed 's/      - //g' | tr '\n' ' ')
    echo "Установка macOS пакетов: $SYSTEM_PACKAGES"
    brew install $SYSTEM_PACKAGES
fi

# 4. Создание виртуального окружения
echo "[4/8] Создание виртуального окружения..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate

# 5. Установка Python зависимостей
echo "[5/8] Установка Python зависимостей..."
pip install --upgrade pip
pip install -r requirements.txt

# 6. Создание директорий проекта
echo "[6/8] Создание директорий проекта..."
mkdir -p reference_images
mkdir -p workspace/{temp,cache,frames,upscaled_frames,intermediate}
mkdir -p publish
mkdir -p logs
mkdir -p config
mkdir -p src

# 7. Копирование шаблонов конфигурации
echo "[7/8] Копирование шаблонов конфигурации..."
if [ ! -f "config.yaml" ]; then
    cp config.yaml.template config.yaml
    echo "⚠️  ВНИМАНИЕ: Отредактируйте config.yaml и добавьте свои API ключи!"
fi

if [ ! -f ".env" ]; then
    cp .env.template .env 2>/dev/null || echo ".env.template не найден"
    echo "⚠️  ВНИМАНИЕ: Отредактируйте .env и добавьте свои API ключи!"
fi

# 8. Настройка прав доступа
echo "[8/8] Настройка прав доступа..."
chmod +x setup.sh
chmod +x main.py

echo ""
echo "=== Установка завершена! ==="
echo ""
echo "Следующие шаги:"
echo "1. Активируйте виртуальное окружение: source venv/bin/activate"
echo "2. Отредактируйте config.yaml и добавьте API ключи"
echo "3. Поместите референсные изображения в папку reference_images/"
echo "4. Запустите проект: python main.py"
echo ""
