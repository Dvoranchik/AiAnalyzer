import os
from pathlib import Path

class Config:
    """Конфигурация приложения"""
    
    # Основные настройки Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'ai-analyzer-secret-key-2023'
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() == 'true'
    HOST = os.environ.get('FLASK_HOST', '0.0.0.0')
    PORT = int(os.environ.get('FLASK_PORT', 5000))
    
    # Пути к папкам
    BASE_DIR = Path(__file__).parent
    UPLOAD_FOLDER = BASE_DIR / 'uploads'
    MODELS_CACHE_FOLDER = BASE_DIR / 'models' / 'cache'
    LOGS_FOLDER = BASE_DIR / 'logs'
    
    # Создание папок если они не существуют
    UPLOAD_FOLDER.mkdir(exist_ok=True)
    MODELS_CACHE_FOLDER.mkdir(parents=True, exist_ok=True)
    LOGS_FOLDER.mkdir(exist_ok=True)
    
    # Настройки загрузки файлов
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB максимальный размер файла
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'flv', 'wmv'}
    
    # Настройки моделей
    TEXT_MODEL_NAME = 'cointegrated/rubert-base-cased-conversational'
    TEXT_MODEL_CACHE_DIR = str(MODELS_CACHE_FOLDER / 'text_models')
    VIDEO_MODEL_CACHE_DIR = str(MODELS_CACHE_FOLDER / 'video_models')
    
    # Настройки анализа текста
    TOXICITY_THRESHOLD = 0.7
    RACISM_THRESHOLD = 0.6
    INSULT_THRESHOLD = 0.65
    
    # Настройки анализа видео
    VIDEO_FRAME_RATE = 1  # Анализировать каждый N-й кадр
    VIDEO_MAX_DURATION = 600  # Максимальная длительность видео в секундах (10 минут)
    
    # Настройки логирования
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # CORS настройки
    CORS_ORIGINS = ['http://localhost:3000', 'http://127.0.0.1:3000']
    
    @staticmethod
    def init_app(app):
        """Инициализация конфигурации для Flask приложения"""
        app.config['SECRET_KEY'] = Config.SECRET_KEY
        app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH
        app.config['UPLOAD_FOLDER'] = str(Config.UPLOAD_FOLDER)
        
        # Создание .gitkeep файла в папке uploads
        gitkeep_path = Config.UPLOAD_FOLDER / '.gitkeep'
        if not gitkeep_path.exists():
            gitkeep_path.touch()

class DevelopmentConfig(Config):
    """Конфигурация для разработки"""
    DEBUG = True
    
class ProductionConfig(Config):
    """Конфигурация для продакшена"""
    DEBUG = False
    LOG_LEVEL = 'WARNING'

class TestingConfig(Config):
    """Конфигурация для тестирования"""
    TESTING = True
    DEBUG = True

# Словарь конфигураций
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
