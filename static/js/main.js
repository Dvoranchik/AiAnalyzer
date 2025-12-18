/**
 * AI Analyzer - Main JavaScript File
 * Общие функции и утилиты для всего приложения
 */

// Глобальные переменные
window.AIAnalyzer = {
    apiBaseUrl: '/api',
    currentAnalysis: null,
    analysisHistory: JSON.parse(localStorage.getItem('analysisHistory') || '[]')
};

// Утилиты
const Utils = {
    /**
     * Форматирование даты и времени
     */
    formatDateTime: function(dateString) {
        const date = new Date(dateString);
        return date.toLocaleString('ru-RU', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
    },

    /**
     * Форматирование времени для видео (MM:SS)
     */
    formatVideoTime: function(seconds) {
        const minutes = Math.floor(seconds / 60);
        const remainingSeconds = Math.floor(seconds % 60);
        return `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
    },

    /**
     * Получение цвета для уровня токсичности
     */
    getToxicityColor: function(score, level) {
        if (level) {
            switch (level.toLowerCase()) {
                case 'безопасно': return 'safe';
                case 'низкий': return 'low';
                case 'средний': return 'medium';
                case 'высокий': return 'high';
                case 'критический': return 'critical';
                default: return 'safe';
            }
        }
        
        // Определение по числовому значению
        if (score < 0.2) return 'safe';
        if (score < 0.4) return 'low';
        if (score < 0.6) return 'medium';
        if (score < 0.8) return 'high';
        return 'critical';
    },

    /**
     * Получение текста уровня опасности
     */
    getDangerLevelText: function(score) {
        if (score < 0.2) return 'Безопасно';
        if (score < 0.4) return 'Низкий риск';
        if (score < 0.6) return 'Средний риск';
        if (score < 0.8) return 'Высокий риск';
        return 'Критический риск';
    },

    /**
     * Обрезка текста до указанной длины
     */
    truncateText: function(text, maxLength = 100) {
        if (text.length <= maxLength) return text;
        return text.substring(0, maxLength) + '...';
    },

    /**
     * Показ уведомления
     */
    showNotification: function(message, type = 'info', duration = 5000) {
        // Создаем контейнер для уведомлений если его нет
        let container = document.getElementById('notification-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'notification-container';
            container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 9999;
                max-width: 400px;
            `;
            document.body.appendChild(container);
        }

        // Создаем уведомление
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show mb-2`;
        notification.style.cssText = 'box-shadow: 0 4px 12px rgba(0,0,0,0.15);';
        
        notification.innerHTML = `
            <div class="d-flex align-items-center">
                <i class="fas fa-${this.getNotificationIcon(type)} me-2"></i>
                <span>${message}</span>
                <button type="button" class="btn-close ms-auto" data-bs-dismiss="alert"></button>
            </div>
        `;

        container.appendChild(notification);

        // Автоматическое удаление
        if (duration > 0) {
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.remove();
                }
            }, duration);
        }
    },

    /**
     * Получение иконки для типа уведомления
     */
    getNotificationIcon: function(type) {
        const icons = {
            'success': 'check-circle',
            'danger': 'exclamation-triangle',
            'warning': 'exclamation-circle',
            'info': 'info-circle'
        };
        return icons[type] || 'info-circle';
    },

    /**
     * Показ модального окна с ошибкой
     */
    showErrorModal: function(title, message, details = null) {
        const modalHtml = `
            <div class="modal fade" id="errorModal" tabindex="-1">
                <div class="modal-dialog">
                    <div class="modal-content">
                        <div class="modal-header bg-danger text-white">
                            <h5 class="modal-title">
                                <i class="fas fa-exclamation-triangle me-2"></i>
                                ${title}
                            </h5>
                            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <p>${message}</p>
                            ${details ? `
                                <div class="mt-3">
                                    <button class="btn btn-outline-secondary btn-sm" type="button" data-bs-toggle="collapse" data-bs-target="#errorDetails">
                                        Показать детали
                                    </button>
                                    <div class="collapse mt-2" id="errorDetails">
                                        <div class="card card-body bg-light">
                                            <pre class="mb-0" style="font-size: 0.8rem;">${details}</pre>
                                        </div>
                                    </div>
                                </div>
                            ` : ''}
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Удаляем предыдущий модал если есть
        const existingModal = document.getElementById('errorModal');
        if (existingModal) {
            existingModal.remove();
        }

        // Добавляем новый модал
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        
        // Показываем модал
        const modal = new bootstrap.Modal(document.getElementById('errorModal'));
        modal.show();

        // Удаляем модал после закрытия
        document.getElementById('errorModal').addEventListener('hidden.bs.modal', function() {
            this.remove();
        });
    }
};

// API клиент
const APIClient = {
    /**
     * Базовый метод для API запросов
     */
    request: async function(endpoint, options = {}) {
        const url = `${window.AIAnalyzer.apiBaseUrl}${endpoint}`;
        
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        const finalOptions = { ...defaultOptions, ...options };

        try {
            const response = await fetch(url, finalOptions);
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `HTTP ${response.status}: ${response.statusText}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API Request Error:', error);
            throw error;
        }
    },

    /**
     * Анализ текста
     */
    analyzeText: async function(text, options = {}) {
        return await this.request('/analyze-text', {
            method: 'POST',
            body: JSON.stringify({ text, ...options })
        });
    },

    /**
     * Анализ видео
     */
    analyzeVideo: async function(videoFile, options = {}) {
        const formData = new FormData();
        formData.append('video', videoFile);
        
        // Добавляем дополнительные опции
        Object.keys(options).forEach(key => {
            formData.append(key, options[key]);
        });

        return await this.request('/analyze-video', {
            method: 'POST',
            headers: {}, // Убираем Content-Type для FormData
            body: formData
        });
    },

    /**
     * Проверка состояния сервиса
     */
    healthCheck: async function() {
        return await this.request('/health');
    }
};

// Управление историей анализа
const HistoryManager = {
    /**
     * Добавление записи в историю
     */
    addToHistory: function(analysisResult, type = 'text') {
        const historyItem = {
            id: Date.now(),
            type: type,
            timestamp: new Date().toISOString(),
            result: analysisResult
        };

        window.AIAnalyzer.analysisHistory.unshift(historyItem);
        
        // Ограничиваем историю 50 записями
        if (window.AIAnalyzer.analysisHistory.length > 50) {
            window.AIAnalyzer.analysisHistory = window.AIAnalyzer.analysisHistory.slice(0, 50);
        }

        this.saveHistory();
        return historyItem;
    },

    /**
     * Сохранение истории в localStorage
     */
    saveHistory: function() {
        try {
            localStorage.setItem('analysisHistory', JSON.stringify(window.AIAnalyzer.analysisHistory));
        } catch (error) {
            console.warn('Не удалось сохранить историю:', error);
        }
    },

    /**
     * Очистка истории
     */
    clearHistory: function() {
        window.AIAnalyzer.analysisHistory = [];
        this.saveHistory();
        Utils.showNotification('История анализа очищена', 'success');
    },

    /**
     * Получение истории по типу
     */
    getHistoryByType: function(type) {
        return window.AIAnalyzer.analysisHistory.filter(item => item.type === type);
    }
};

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    // Проверка состояния API
    APIClient.healthCheck()
        .then(response => {
            console.log('API Status:', response);
        })
        .catch(error => {
            console.warn('API недоступен:', error);
            Utils.showNotification('Предупреждение: API сервер может быть недоступен', 'warning');
        });

    // Инициализация Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Обработка навигации
    const navLinks = document.querySelectorAll('.navbar-nav .nav-link');
    navLinks.forEach(link => {
        if (link.href === window.location.href) {
            link.classList.add('active');
        }
    });

    // Плавная прокрутка для якорных ссылок
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Обработка кнопки "Наверх"
    const scrollToTopBtn = document.createElement('button');
    scrollToTopBtn.innerHTML = '<i class="fas fa-arrow-up"></i>';
    scrollToTopBtn.className = 'btn btn-primary position-fixed';
    scrollToTopBtn.style.cssText = `
        bottom: 20px;
        right: 20px;
        z-index: 1000;
        border-radius: 50%;
        width: 50px;
        height: 50px;
        display: none;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    `;
    scrollToTopBtn.title = 'Наверх';
    document.body.appendChild(scrollToTopBtn);

    // Показ/скрытие кнопки "Наверх"
    window.addEventListener('scroll', function() {
        if (window.pageYOffset > 300) {
            scrollToTopBtn.style.display = 'block';
        } else {
            scrollToTopBtn.style.display = 'none';
        }
    });

    // Обработчик клика по кнопке "Наверх"
    scrollToTopBtn.addEventListener('click', function() {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
});

// Экспорт для использования в других модулях
window.Utils = Utils;
window.APIClient = APIClient;
window.HistoryManager = HistoryManager;
