/**
 * AI Analyzer - Video Analysis JavaScript
 * Функциональность для анализа видео на агрессивное поведение
 */

class VideoAnalyzer {
    constructor() {
        this.form = document.getElementById('videoAnalysisForm');
        this.videoInput = document.getElementById('videoInput');
        this.uploadArea = document.getElementById('uploadArea');
        this.selectFileBtn = document.getElementById('selectFileBtn');
        this.analyzeBtn = document.getElementById('analyzeVideoBtn');
        this.resultsContainer = document.getElementById('videoAnalysisResults');
        this.loadingSpinner = document.getElementById('videoLoadingSpinner');
        this.historyContainer = document.getElementById('videoAnalysisHistory');
        this.fileInfo = document.getElementById('fileInfo');
        this.removeFileBtn = document.getElementById('removeFileBtn');
        
        this.selectedFile = null;
        this.isAnalyzing = false;
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadHistory();
    }

    setupEventListeners() {
        // Обработка формы
        this.form.addEventListener('submit', (e) => {
            e.preventDefault();
            this.analyzeVideo();
        });

        // Выбор файла
        this.selectFileBtn.addEventListener('click', () => {
            this.videoInput.click();
        });

        this.videoInput.addEventListener('change', (e) => {
            this.handleFileSelect(e.target.files[0]);
        });

        // Drag & Drop
        this.uploadArea.addEventListener('click', () => {
            if (!this.selectedFile) {
                this.videoInput.click();
            }
        });

        this.uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            this.uploadArea.classList.add('dragover');
        });

        this.uploadArea.addEventListener('dragleave', () => {
            this.uploadArea.classList.remove('dragover');
        });

        this.uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            this.uploadArea.classList.remove('dragover');
            
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleFileSelect(files[0]);
            }
        });

        // Удаление файла
        this.removeFileBtn.addEventListener('click', () => {
            this.clearFile();
        });

        // Очистка истории
        document.getElementById('clearVideoHistoryBtn').addEventListener('click', () => {
            this.clearHistory();
        });
    }

    handleFileSelect(file) {
        if (!file) return;

        // Проверка типа файла
        if (!file.type.startsWith('video/')) {
            Utils.showNotification('Выберите видео файл', 'warning');
            return;
        }

        // Проверка размера файла (500MB)
        const maxSize = 500 * 1024 * 1024;
        if (file.size > maxSize) {
            Utils.showNotification('Файл слишком большой. Максимальный размер: 500MB', 'warning');
            return;
        }

        this.selectedFile = file;
        this.displayFileInfo(file);
        this.analyzeBtn.disabled = false;
    }

    displayFileInfo(file) {
        document.getElementById('fileName').textContent = file.name;
        document.getElementById('fileSize').textContent = this.formatFileSize(file.size);
        document.getElementById('fileType').textContent = file.type;
        
        this.fileInfo.classList.remove('d-none');
        this.uploadArea.style.display = 'none';
    }

    clearFile() {
        this.selectedFile = null;
        this.videoInput.value = '';
        this.fileInfo.classList.add('d-none');
        this.uploadArea.style.display = 'block';
        this.analyzeBtn.disabled = true;
    }

    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    async analyzeVideo() {
        if (this.isAnalyzing || !this.selectedFile) return;

        this.setAnalyzing(true);

        try {
            // Получаем параметры анализа
            const analysisDepth = document.getElementById('analysisDepth').value;
            const frameRate = document.getElementById('frameRate').value;

            const result = await APIClient.analyzeVideo(this.selectedFile, {
                analysis_depth: analysisDepth,
                frame_rate: frameRate
            });
            
            if (result.success) {
                this.displayResults(result);
                HistoryManager.addToHistory(result, 'video');
                this.loadHistory();
                Utils.showNotification('Анализ видео завершен', 'success');
            } else {
                throw new Error(result.error || 'Неизвестная ошибка анализа');
            }
        } catch (error) {
            console.error('Ошибка анализа видео:', error);
            this.showError('Ошибка анализа видео', error.message);
            Utils.showNotification('Ошибка при анализе видео', 'danger');
        } finally {
            this.setAnalyzing(false);
        }
    }

    setAnalyzing(analyzing) {
        this.isAnalyzing = analyzing;
        
        if (analyzing) {
            this.analyzeBtn.disabled = true;
            this.analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Анализируем...';
            this.loadingSpinner.classList.remove('d-none');
            this.resultsContainer.classList.add('d-none');
            
            // Симуляция прогресса
            this.simulateProgress();
        } else {
            this.analyzeBtn.disabled = this.selectedFile ? false : true;
            this.analyzeBtn.innerHTML = '<i class="fas fa-play me-2"></i>Анализировать видео';
            this.loadingSpinner.classList.add('d-none');
            this.resultsContainer.classList.remove('d-none');
        }
    }

    simulateProgress() {
        const progressBar = document.getElementById('analysisProgress');
        const progressText = document.getElementById('progressText');
        
        const steps = [
            { progress: 10, text: 'Загрузка видео...' },
            { progress: 25, text: 'Извлечение ключевых кадров...' },
            { progress: 40, text: 'Анализ кадров с помощью LLM...' },
            { progress: 65, text: 'Детекция людей и движений...' },
            { progress: 80, text: 'Анализ поведенческих паттернов...' },
            { progress: 95, text: 'Формирование отчета...' },
            { progress: 100, text: 'Анализ завершен!' }
        ];

        let currentStep = 0;
        const interval = setInterval(() => {
            if (currentStep < steps.length && this.isAnalyzing) {
                const step = steps[currentStep];
                progressBar.style.width = `${step.progress}%`;
                progressText.textContent = step.text;
                currentStep++;
            } else {
                clearInterval(interval);
            }
        }, 2000);
    }

    displayResults(result) {
        const template = document.getElementById('videoResultTemplate');
        const clone = template.content.cloneNode(true);
        
        // Основные данные
        const analysis = result.analysis;
        const violenceScore = analysis.violence_score || 0;
        const dangerLevel = analysis.danger_level || 'безопасно';
        const eventType = analysis.event_type || 'неизвестно';
        
        // Прогресс-бар агрессии
        const progressBar = clone.querySelector('.progress-bar');
        const progressText = clone.querySelector('.progress-text');
        const violenceBadge = clone.querySelector('#violenceBadge');
        
        const percentage = Math.round(violenceScore * 100);
        const colorClass = this.getViolenceColor(violenceScore, dangerLevel);
        
        progressBar.style.width = `${percentage}%`;
        progressBar.className = `progress-bar ${colorClass}`;
        progressText.textContent = `${percentage}%`;
        
        violenceBadge.textContent = dangerLevel;
        violenceBadge.className = `badge fs-6 ${colorClass}`;

        // Тип события
        clone.querySelector('#eventType').textContent = this.getEventTypeText(eventType);

        // Анализ участников
        const participantAnalysis = analysis.participant_analysis;
        if (participantAnalysis && participantAnalysis.total_people > 0) {
            this.displayParticipantAnalysis(clone, participantAnalysis);
        }

        // Проблемные моменты
        if (analysis.problematic_moments && analysis.problematic_moments.length > 0) {
            this.displayTimeline(clone, analysis.problematic_moments);
        }

        // Обнаруженное поведение
        if (analysis.detected_behaviors && analysis.detected_behaviors.length > 0) {
            this.displayDetectedBehaviors(clone, analysis.detected_behaviors);
        }

        // Детали анализа
        const analysisMethod = clone.querySelector('#videoAnalysisMethod');
        const methodText = this.getAnalysisMethodText(analysis.video_info?.analysis_method);
        analysisMethod.textContent = methodText;

        const framesAnalyzed = clone.querySelector('#framesAnalyzed');
        framesAnalyzed.textContent = analysis.video_info?.frames_analyzed || '-';

        const analysisTime = clone.querySelector('#videoAnalysisTime');
        analysisTime.textContent = Utils.formatDateTime(analysis.timestamp);

        // Очищаем контейнер и добавляем результат
        this.resultsContainer.innerHTML = '';
        this.resultsContainer.appendChild(clone);
    }

    displayParticipantAnalysis(clone, participantAnalysis) {
        const section = clone.querySelector('#participantSection');
        
        clone.querySelector('#totalPeople').textContent = participantAnalysis.total_people || 0;
        clone.querySelector('#aggressors').textContent = participantAnalysis.aggressors || 0;
        clone.querySelector('#victims').textContent = participantAnalysis.victims || 0;
        clone.querySelector('#bystanders').textContent = participantAnalysis.bystanders || 0;
        
        section.style.display = 'block';
    }

    displayTimeline(clone, moments) {
        const section = clone.querySelector('#timelineSection');
        const timeline = clone.querySelector('#videoTimeline');
        
        moments.forEach(moment => {
            const timelineItem = document.createElement('div');
            timelineItem.className = 'timeline-item';
            
            const severity = this.getSeverityClass(moment.severity);
            
            timelineItem.innerHTML = `
                <div class="severity-indicator ${severity}"></div>
                <div class="timeline-time">${moment.timestamp}</div>
                <div class="timeline-description">
                    <div class="timeline-title">${moment.type || 'Инцидент'}</div>
                    <small class="text-muted timeline-details">${moment.description || ''}</small>
                </div>
            `;
            
            timeline.appendChild(timelineItem);
        });
        
        section.style.display = 'block';
    }

    displayDetectedBehaviors(clone, behaviors) {
        const section = clone.querySelector('#behaviorsSection');
        const container = clone.querySelector('#detectedBehaviors');
        
        behaviors.forEach(behavior => {
            const behaviorItem = document.createElement('div');
            behaviorItem.className = 'badge bg-warning me-2 mb-2';
            behaviorItem.textContent = this.getBehaviorText(behavior);
            container.appendChild(behaviorItem);
        });
        
        section.style.display = 'block';
    }

    getViolenceColor(score, level) {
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
        
        return Utils.getToxicityColor(score);
    }

    getEventTypeText(eventType) {
        const types = {
            'fight': 'Драка',
            'conflict': 'Конфликт',
            'bullying': 'Буллинг',
            'crowd_gathering': 'Скопление людей',
            'normal_activity': 'Обычная активность',
            'unknown': 'Неопределено'
        };
        
        return types[eventType] || eventType;
    }

    getBehaviorText(behavior) {
        const behaviors = {
            'aggressive_gestures': 'Агрессивные жесты',
            'physical_contact': 'Физический контакт',
            'crowd_behavior': 'Поведение толпы',
            'rapid_movement': 'Быстрые движения',
            'violence_detected': 'Обнаружено насилие'
        };
        
        return behaviors[behavior] || behavior;
    }

    getSeverityClass(severity) {
        const classes = {
            'низкая': 'severity-low',
            'средняя': 'severity-medium',
            'высокая': 'severity-high',
            'критическая': 'severity-critical'
        };
        
        return classes[severity] || 'severity-low';
    }

    getAnalysisMethodText(method) {
        const methods = {
            'local_llm': 'Локальные языковые модели',
            'fallback': 'Базовый анализ',
            'opencv_analysis': 'Анализ OpenCV',
            'combined': 'Комбинированный анализ'
        };
        
        return methods[method] || method || 'Неизвестно';
    }

    loadHistory() {
        const videoHistory = HistoryManager.getHistoryByType('video');
        
        if (videoHistory.length === 0) {
            this.historyContainer.innerHTML = '<p class="text-muted text-center">История анализа видео пуста</p>';
            return;
        }

        const historyHtml = videoHistory.slice(0, 10).map(item => {
            const result = item.result;
            const analysis = result.analysis;
            const score = Math.round((analysis.violence_score || 0) * 100);
            const dangerLevel = analysis.danger_level || 'безопасно';
            const eventType = this.getEventTypeText(analysis.event_type);
            const colorClass = this.getViolenceColor(analysis.violence_score, dangerLevel);
            
            return `
                <div class="video-history-item border-bottom pb-3 mb-3">
                    <div class="row">
                        <div class="col-md-8">
                            <div class="mb-1">
                                <strong>Файл:</strong> ${Utils.truncateText(result.filename || 'Неизвестно', 40)}
                            </div>
                            <div class="mb-1">
                                <strong>Тип события:</strong> ${eventType}
                            </div>
                            <small class="text-muted">${Utils.formatDateTime(item.timestamp)}</small>
                        </div>
                        <div class="col-md-4 text-end">
                            <span class="badge ${colorClass}">${dangerLevel}</span>
                            <div class="mt-1">
                                <small class="text-muted">Агрессия: ${score}%</small>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        this.historyContainer.innerHTML = historyHtml;
    }

    clearHistory() {
        if (confirm('Вы уверены, что хотите очистить историю анализа видео?')) {
            // Удаляем только видео записи
            window.AIAnalyzer.analysisHistory = window.AIAnalyzer.analysisHistory.filter(
                item => item.type !== 'video'
            );
            HistoryManager.saveHistory();
            this.loadHistory();
            Utils.showNotification('История анализа видео очищена', 'success');
        }
    }

    showError(title, message) {
        this.resultsContainer.innerHTML = `
            <div class="alert alert-danger">
                <h6><i class="fas fa-exclamation-triangle me-2"></i>${title}</h6>
                <p class="mb-0">${message}</p>
            </div>
        `;
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    new VideoAnalyzer();
});
