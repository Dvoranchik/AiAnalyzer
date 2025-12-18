#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для настройки логирования
"""

import logging
import os
from datetime import datetime
from pathlib import Path

def setup_logger(app):
    """Настройка логирования для Flask приложения"""
    
    # Создание папки для логов
    logs_dir = Path(app.config.get('LOGS_FOLDER', 'logs'))
    logs_dir.mkdir(exist_ok=True)
    
    # Настройка уровня логирования
    log_level = getattr(logging, app.config.get('LOG_LEVEL', 'INFO').upper())
    
    # Формат логов
    log_format = app.config.get('LOG_FORMAT', 
                               '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Настройка основного логгера приложения
    app.logger.setLevel(log_level)
    
    # Удаление существующих обработчиков
    for handler in app.logger.handlers[:]:
        app.logger.removeHandler(handler)
    
    # Создание обработчика для файла
    log_file = logs_dir / f'ai_analyzer_{datetime.now().strftime("%Y%m%d")}.log'
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(log_level)
    file_formatter = logging.Formatter(log_format)
    file_handler.setFormatter(file_formatter)
    
    # Создание обработчика для консоли
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_formatter = logging.Formatter(log_format)
    console_handler.setFormatter(console_formatter)
    
    # Добавление обработчиков
    app.logger.addHandler(file_handler)
    app.logger.addHandler(console_handler)
    
    # Настройка логгеров для библиотек
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    logging.getLogger('transformers').setLevel(logging.WARNING)
    logging.getLogger('torch').setLevel(logging.WARNING)
    
    app.logger.info("Логирование настроено успешно")
    app.logger.info(f"Уровень логирования: {app.config.get('LOG_LEVEL', 'INFO')}")
    app.logger.info(f"Файл логов: {log_file}")

def get_logger(name):
    """Получить настроенный логгер для модуля"""
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # Настройка логгера если он еще не настроен
        logger.setLevel(logging.INFO)
        
        # Создание обработчика для консоли
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger
