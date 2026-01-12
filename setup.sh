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
    # Проверка версии Python, установка, если нужна 3.10+
    PYTHON_VERSION=$(python3 -c 'import sys; print("{}.{}".format(sys.version_info.major, sys.version_info.minor))' 2>/dev/null || echo "0.0")
    REQUIRED_PYTHON_MAJOR=3
    REQUIRED_PYTHON_MINOR=10

    if (( $(echo "$PYTHON_VERSION" | cut -d'.' -f1) < $REQUIRED_PYTHON_MAJOR )) || \
       (( $(echo "$PYTHON_VERSION" | cut -d'.' -f1) == $REQUIRED_PYTHON_MAJOR && $(echo "$PYTHON_VERSION" | cut -d'.' -f2) < $REQUIRED_PYTHON_MINOR )); then
        echo "Python $REQUIRED_PYTHON_MAJOR.$REQUIRED_PYTHON_MINOR+ не найден. Установка..."
        if [ "$OS_NAME" == "ubuntu" ]; then
            sudo apt-get install -y python3.$REQUIRED_PYTHON_MINOR python3-pip python3-venv
            sudo update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.$REQUIRED_PYTHON_MINOR 1
        elif [ "$OS_NAME" == "macos" ]; then
            brew install python@$REQUIRED_PYTHON_MAJOR.$REQUIRED_PYTHON_MINOR
        fi
    else
        echo "Python 3 уже установлен: $(python3 --version)"
    fi

# 3. Установка системных зависимостей (из config.yaml)
echo "[3/8] Установка системных зависимостей..."

    # Системные пакеты для Ubuntu
    UBUNTU_PACKAGES=(
        ffmpeg
        imagemagick
        libmagickwand-dev
        build-essential
        libssl-dev
        libffi-dev
        python3-dev
        redis-server
        git
        python3-venv
    )

    echo "Установка Ubuntu пакетов: ${UBUNTU_PACKAGES[*]}"
    sudo apt-get install -y "${UBUNTU_PACKAGES[@]}"
elif [ "$OS_NAME" == "macos" ]; then
    # Системные пакеты для macOS
    MACOS_PACKAGES=(
        ffmpeg
        imagemagick
        libtool
        pkg-config
        readline
        openssl@1.1
        tcl-tk
        git
    )

    echo "Установка macOS пакетов: ${MACOS_PACKAGES[*]}"
    brew install "${MACOS_PACKAGES[@]}"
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
