# 🚀 Инструкция по установке AI Analyzer

## 📋 Требования

- **Python 3.8+** (рекомендуется Python 3.11 или 3.12)
- **Виртуальное окружение** (рекомендуется)

## ⚡ Быстрый старт (для Python 3.13)

Если у вас Python 3.13 и возникают проблемы с установкой, используйте минимальную версию:

### 1. Создайте виртуальное окружение
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 2. Установите минимальные зависимости
```bash
pip install -r requirements-minimal.txt
```

### 3. Запустите сервер
```bash
python app.py
```

### 4. Откройте в браузере
```
http://localhost:5000
```

## 🔧 Полная установка с ML моделями

### Для Python 3.8-3.12 (рекомендуется)

```bash
# 1. Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate     # Windows

# 2. Обновите pip
pip install --upgrade pip setuptools wheel

# 3. Установите зависимости
pip install -r requirements.txt

# 4. Запустите сервер
python app.py
```

## 🤖 Установка локальных LLM (опционально)

### Ollama (рекомендуется)
```bash
# Установите Ollama
pip install ollama

# Скачайте модель (выберите одну)
ollama pull llama3.2:3b      # Быстрая модель
ollama pull mistral:7b       # Более точная модель
ollama pull llava:7b         # Для анализа изображений
```

### Transformers + PyTorch
```bash
pip install torch transformers
```

### llama.cpp (для GGUF моделей)
```bash
pip install llama-cpp-python
```

## 🎥 Для анализа видео

```bash
# Установите OpenCV
pip install opencv-python

# Для обработки видео
pip install moviepy
```

## 🐛 Решение проблем

### Python 3.13 - ошибка distutils
```bash
# Используйте минимальную версию
pip install -r requirements-minimal.txt

# Или установите setuptools
pip install setuptools
```

### Ошибки с PyTorch
```bash
# Для CPU версии
pip install torch --index-url https://download.pytorch.org/whl/cpu

# Для GPU (CUDA)
pip install torch --index-url https://download.pytorch.org/whl/cu118
```

### Проблемы с OpenCV
```bash
# Попробуйте headless версию
pip install opencv-python-headless
```

## 📁 Структура проекта

```
AiAnalyzer/
├── app.py                    # Главный файл сервера
├── config.py                 # Конфигурация
├── requirements.txt          # Полные зависимости
├── requirements-minimal.txt  # Минимальные зависимости
├── models/                   # ML модели
├── templates/                # HTML шаблоны
├── static/                   # CSS, JS, изображения
├── utils/                    # Утилиты
└── uploads/                  # Загруженные файлы
```

## 🔧 Конфигурация

Отредактируйте `config.py` для настройки:

- Порт сервера (по умолчанию 5000)
- Пути к моделям
- Максимальный размер файлов
- Пороги токсичности

## 🚀 Режимы работы

### 1. Базовый режим (без ML)
- Анализ по ключевым словам
- Веб-интерфейс
- История анализа

### 2. С локальными LLM
- Глубокий анализ текста
- Объяснения на русском языке
- Анализ видео кадров

### 3. Полный режим
- Все возможности
- Компьютерное зрение
- Обработка видео

## 📞 Поддержка

При возникновении проблем:

1. Проверьте версию Python: `python --version`
2. Обновите pip: `pip install --upgrade pip`
3. Используйте минимальную версию для тестирования
4. Проверьте логи в консоли

## 🎯 Готово!

После успешной установки откройте `http://localhost:5000` и начните использовать AI Analyzer!
