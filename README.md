# AI Analyzer - Анализатор токсичности контента

Веб-приложение для анализа токсичности текста и видео с использованием локальных языковых моделей.

## Возможности

### 📝 Анализ текста
- Определение токсичных высказываний
- Выявление расизма и дискриминации
- Обнаружение унижений и оскорблений
- Чат-интерфейс для интерактивного анализа

### 🎥 Анализ видео
- Детекция драк и агрессивного поведения
- Выявление буллинга и унижений
- Анализ поведенческих паттернов
- Поддержка различных видео форматов

## Технологии

- **Backend**: Flask, Python
- **ML модели**: Transformers, PyTorch
- **Видео обработка**: OpenCV, MoviePy
- **Frontend**: HTML5, CSS3, JavaScript
- **UI**: Bootstrap, современный responsive дизайн

## Установка

1. Клонируйте репозиторий:
```bash
git clone https://github.com/Dvoranchik/AiAnalyzer.git
cd AiAnalyzer
```

2. Создайте виртуальное окружение:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

3. Установите зависимости:
```bash
pip install -r requirements.txt
```

4. Запустите приложение:
```bash
python app.py
```

5. Откройте браузер и перейдите по адресу: `http://localhost:5000`

## Использование

### Анализ текста
1. Перейдите на вкладку "Анализ текста"
2. Введите текст в чат
3. Получите результаты анализа с оценкой токсичности

### Анализ видео
1. Перейдите на вкладку "Анализ видео"
2. Загрузите видео файл
3. Дождитесь завершения анализа
4. Просмотрите результаты с временными метками

## API

### Анализ текста
```
POST /api/analyze-text
Content-Type: application/json

{
  "text": "Текст для анализа"
}
```

### Анализ видео
```
POST /api/analyze-video
Content-Type: multipart/form-data

video: файл видео
```

## Структура проекта

```
AiAnalyzer/
├── app.py                 # Основное приложение
├── config.py             # Конфигурация
├── requirements.txt      # Зависимости
├── models/              # ML модели
│   ├── text_analyzer.py
│   ├── video_analyzer.py
│   └── model_loader.py
├── routes/              # Маршруты Flask
│   ├── text_analysis.py
│   └── video_analysis.py
├── templates/           # HTML шаблоны
│   ├── base.html
│   ├── text_chat.html
│   └── video_upload.html
├── static/             # Статические файлы
│   ├── css/
│   ├── js/
│   └── images/
├── utils/              # Утилиты
│   ├── text_preprocessing.py
│   ├── video_processing.py
│   └── logger.py
├── uploads/            # Загруженные файлы
└── tests/              # Тесты
```

## Лицензия

MIT License

## Автор

Создано с помощью Codegen AI
