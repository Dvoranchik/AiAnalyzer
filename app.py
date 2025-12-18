#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Analyzer - Главное приложение
Веб-сервер для анализа токсичности текста и видео
"""

import os
import logging
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config import config
from utils.logger import setup_logger
from models.text_analyzer import TextAnalyzer
from models.video_analyzer import VideoAnalyzer

def create_app(config_name=None):
    """Фабрика приложений Flask"""
    if config_name is None:
        config_name = os.environ.get('FLASK_CONFIG', 'default')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Инициализация конфигурации
    config[config_name].init_app(app)
    
    # Настройка CORS
    CORS(app, origins=app.config.get('CORS_ORIGINS', ['*']))
    
    # Настройка логирования
    setup_logger(app)
    
    # Инициализация анализаторов (ленивая загрузка)
    app.text_analyzer = None
    app.video_analyzer = None
    
    return app

# Создание приложения
app = create_app()

def get_text_analyzer():
    """Получить экземпляр анализатора текста (ленивая загрузка)"""
    if app.text_analyzer is None:
        app.logger.info("Инициализация анализатора текста...")
        app.text_analyzer = TextAnalyzer()
    return app.text_analyzer

def get_video_analyzer():
    """Получить экземпляр анализатора видео (ленивая загрузка)"""
    if app.video_analyzer is None:
        app.logger.info("Инициализация анализатора видео...")
        app.video_analyzer = VideoAnalyzer()
    return app.video_analyzer

def allowed_file(filename, allowed_extensions):
    """Проверка разрешенного расширения файла"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

# Основные маршруты
@app.route('/')
def index():
    """Главная страница"""
    return render_template('base.html')

@app.route('/text-chat')
def text_chat():
    """Страница чата для анализа текста"""
    return render_template('text_chat.html')

@app.route('/video-upload')
def video_upload():
    """Страница загрузки видео"""
    return render_template('video_upload.html')

# API маршруты
@app.route('/api/analyze-text', methods=['POST'])
def analyze_text():
    """API для анализа текста"""
    try:
        data = request.get_json()
        if not data or 'text' not in data:
            return jsonify({
                'error': 'Не указан текст для анализа',
                'success': False
            }), 400
        
        text = data['text'].strip()
        if not text:
            return jsonify({
                'error': 'Текст не может быть пустым',
                'success': False
            }), 400
        
        app.logger.info(f"Анализ текста: {text[:50]}...")
        
        # Получаем анализатор и выполняем анализ
        analyzer = get_text_analyzer()
        result = analyzer.analyze(text)
        
        app.logger.info(f"Результат анализа: {result}")
        
        return jsonify({
            'success': True,
            'text': text,
            'analysis': result,
            'timestamp': result.get('timestamp')
        })
        
    except Exception as e:
        app.logger.error(f"Ошибка при анализе текста: {str(e)}")
        return jsonify({
            'error': f'Ошибка анализа: {str(e)}',
            'success': False
        }), 500

@app.route('/api/analyze-video', methods=['POST'])
def analyze_video():
    """API для анализа видео"""
    try:
        if 'video' not in request.files:
            return jsonify({
                'error': 'Не выбран файл для загрузки',
                'success': False
            }), 400
        
        file = request.files['video']
        if file.filename == '':
            return jsonify({
                'error': 'Не выбран файл',
                'success': False
            }), 400
        
        if not allowed_file(file.filename, app.config['ALLOWED_VIDEO_EXTENSIONS']):
            return jsonify({
                'error': f'Неподдерживаемый формат файла. Разрешены: {", ".join(app.config["ALLOWED_VIDEO_EXTENSIONS"])}',
                'success': False
            }), 400
        
        # Сохранение файла
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        app.logger.info(f"Загружен файл: {filename}")
        
        # Анализ видео
        analyzer = get_video_analyzer()
        result = analyzer.analyze(filepath)
        
        # Удаление временного файла
        try:
            os.remove(filepath)
        except:
            pass
        
        app.logger.info(f"Результат анализа видео: {result}")
        
        return jsonify({
            'success': True,
            'filename': filename,
            'analysis': result,
            'timestamp': result.get('timestamp')
        })
        
    except Exception as e:
        app.logger.error(f"Ошибка при анализе видео: {str(e)}")
        return jsonify({
            'error': f'Ошибка анализа видео: {str(e)}',
            'success': False
        }), 500

@app.route('/api/health')
def health_check():
    """Проверка состояния сервиса"""
    return jsonify({
        'status': 'healthy',
        'service': 'AI Analyzer',
        'version': '1.0.0'
    })

# Обработчики ошибок
@app.errorhandler(404)
def not_found(error):
    """Обработчик 404 ошибки"""
    return render_template('base.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """Обработчик 500 ошибки"""
    app.logger.error(f"Внутренняя ошибка сервера: {str(error)}")
    return jsonify({
        'error': 'Внутренняя ошибка сервера',
        'success': False
    }), 500

@app.errorhandler(413)
def too_large(error):
    """Обработчик ошибки превышения размера файла"""
    return jsonify({
        'error': 'Файл слишком большой. Максимальный размер: 500MB',
        'success': False
    }), 413

if __name__ == '__main__':
    # Запуск приложения
    app.logger.info("Запуск AI Analyzer...")
    app.logger.info(f"Режим отладки: {app.config['DEBUG']}")
    
    app.run(
        host=app.config.get('HOST', '0.0.0.0'),
        port=app.config.get('PORT', 5000),
        debug=app.config.get('DEBUG', True)
    )
