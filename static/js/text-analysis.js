/**
 * AI Analyzer - Text Analysis JavaScript
 * Функциональность для анализа токсичности текста
 */

class TextAnalyzer {
    constructor() {
        this.form = document.getElementById('textAnalysisForm');
        this.textInput = document.getElementById('textInput');
        this.analyzeBtn = document.getElementById('analyzeBtn');
        this.resultsContainer = document.getElementById('analysisResults');
        this.loadingSpinner = document.getElementById('loadingSpinner');
        this.historyContainer = document.getElementById('analysisHistory');
        this.charCount = document.getElementById('charCount');
        
        this.isAnalyzing = false;
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadHistory();
        this.updateCharCount();
    }

    setupEventListeners() {
        // Обработка формы
        this.form.addEventListener('submit', (e) => {
            e.preventDefault();
            this.analyzeText();
        });

        // Подсчет символов
        this.textInput.addEventListener('input', () => {
            this.updateCharCount();
        });

        // Примеры текстов
        document.querySelectorAll('.example-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const exampleText = e.target.dataset.text;
                this.textInput.value = exampleText;
                this.updateCharCount();
                this.textInput.focus();
            });
        });

        // Очистка истории
        document.getElementById('clearHistoryBtn').addEventListener('click', () => {
            this.clearHistory();
        });
    }

    updateCharCount() {
        const count = this.textInput.value.length;
        this.charCount.textContent = count;
        
        // Изменение цвета в зависимости от длины
        if (count > 1000) {
            this.charCount.className = 'text-danger';
        } else if (count > 500) {
            this.charCount.className = 'text-warning';
        } else {
            this.charCount.className = 'text-muted';
        }
    }

    async analyzeText() {
        if (this.isAnalyzing) return;

        const text = this.textInput.value.trim();
        if (!text) {
            Utils.showNotification('Введите текст для анализа', 'warning');
            return;
        }

        this.setAnalyzing(true);

        try {
            const result = await APIClient.analyzeText(text);
            
            if (result.success) {
                this.displayResults(result);
                HistoryManager.addToHistory(result, 'text');
                this.loadHistory();
                Utils.showNotification('Анализ текста завершен', 'success');
            } else {
                throw new Error(result.error || 'Неизвестная ошибка анализа');
            }
        } catch (error) {
            console.error('Ошибка анализа текста:', error);
            this.showError('Ошибка анализа', error.message);
            Utils.showNotification('Ошибка при анализе текста', 'danger');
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
        } else {
            this.analyzeBtn.disabled = false;
            this.analyzeBtn.innerHTML = '<i class="fas fa-search me-2"></i>Анализировать текст';
            this.loadingSpinner.classList.add('d-none');
            this.resultsContainer.classList.remove('d-none');
        }
    }

    displayResults(result) {
        const template = document.getElementById('resultTemplate');
        const clone = template.content.cloneNode(true);
        
        // Основные данные
        const analysis = result.analysis;
        const overallScore = analysis.overall_toxicity_score || 0;
        const dangerLevel = analysis.danger_level || 'безопасно';
        const isToxic = analysis.is_toxic || false;
        
        // Прогресс-бар
        const progressBar = clone.querySelector('.progress-bar');
        const progressText = clone.querySelector('.progress-text');
        const dangerBadge = clone.querySelector('#dangerBadge');
        
        const percentage = Math.round(overallScore * 100);
        const colorClass = Utils.getToxicityColor(overallScore, dangerLevel);
        
        progressBar.style.width = `${percentage}%`;
        progressBar.className = `progress-bar ${colorClass}`;
        progressText.textContent = `${percentage}%`;
        
        dangerBadge.textContent = dangerLevel;
        dangerBadge.className = `badge fs-6 ${colorClass}`;

        // Категории (если есть данные от LLM)
        const llmAnalysis = analysis.detailed_analysis?.llm_analysis;
        if (llmAnalysis && llmAnalysis.category_scores) {
            this.displayCategoryScores(clone, llmAnalysis.category_scores);
        }

        // Обнаруженные проблемы
        if (analysis.detected_violations && analysis.detected_violations.length > 0) {
            this.displayDetectedIssues(clone, analysis.detected_violations);
        }

        // Объяснение от LLM
        if (llmAnalysis && llmAnalysis.explanation) {
            this.displayLLMExplanation(clone, llmAnalysis.explanation);
        }

        // Метод анализа
        const analysisMethod = clone.querySelector('#analysisMethod');
        const methodText = this.getAnalysisMethodText(analysis.analysis_method);
        analysisMethod.textContent = methodText;

        // Время анализа
        const analysisTime = clone.querySelector('#analysisTime');
        analysisTime.textContent = Utils.formatDateTime(analysis.timestamp);

        // Очищаем контейнер и добавляем результат
        this.resultsContainer.innerHTML = '';
        this.resultsContainer.appendChild(clone);
    }

    displayCategoryScores(clone, categoryScores) {
        const categoryContainer = clone.querySelector('#categoryScores');
        const scoresContainer = clone.querySelector('.category-scores');
        
        const categories = {
            'general_toxicity': 'Общая токсичность',
            'insults': 'Оскорбления',
            'threats': 'Угрозы',
            'racism': 'Расизм',
            'profanity': 'Ненормативная лексика'
        };

        let hasScores = false;
        Object.entries(categoryScores).forEach(([key, score]) => {
            if (score > 0) {
                hasScores = true;
                const categoryDiv = document.createElement('div');
                categoryDiv.className = 'category-score';
                
                const percentage = Math.round((score / 10) * 100);
                const colorClass = Utils.getToxicityColor(score / 10);
                
                categoryDiv.innerHTML = `
                    <div class="category-name">
                        <span>${categories[key] || key}</span>
                        <span class="badge ${colorClass}">${score}/10</span>
                    </div>
                    <div class="progress" style="height: 20px;">
                        <div class="progress-bar ${colorClass}" style="width: ${percentage}%"></div>
                    </div>
                `;
                
                scoresContainer.appendChild(categoryDiv);
            }
        });

        if (hasScores) {
            categoryContainer.style.display = 'block';
        }
    }

    displayDetectedIssues(clone, violations) {
        const issuesContainer = clone.querySelector('#detectedIssues');
        const issuesDiv = clone.querySelector('.detected-issues');
        
        violations.forEach(violation => {
            const issueDiv = document.createElement('div');
            const severity = violation.score > 0.7 ? 'high-severity' : 
                           violation.score > 0.4 ? 'medium-severity' : '';
            
            issueDiv.className = `issue-item ${severity}`;
            issueDiv.innerHTML = `
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <strong>${violation.category}</strong>
                        ${violation.keywords ? `<br><small class="text-muted">Найдено: ${violation.keywords.join(', ')}</small>` : ''}
                    </div>
                    <span class="badge bg-warning">${Math.round(violation.score * 100)}%</span>
                </div>
            `;
            
            issuesDiv.appendChild(issueDiv);
        });

        issuesContainer.style.display = 'block';
    }

    displayLLMExplanation(clone, explanation) {
        const explanationContainer = clone.querySelector('#llmExplanation');
        const explanationText = clone.querySelector('.explanation-text');
        
        explanationText.textContent = explanation;
        explanationContainer.style.display = 'block';
    }

    getAnalysisMethodText(method) {
        const methods = {
            'local_llm': 'Локальная языковая модель',
            'combined_fallback': 'Комбинированный анализ',
            'keyword_analysis': 'Анализ по ключевым словам',
            'statistical_fallback': 'Статистический анализ'
        };
        
        return methods[method] || method || 'Неизвестно';
    }

    loadHistory() {
        const textHistory = HistoryManager.getHistoryByType('text');
        
        if (textHistory.length === 0) {
            this.historyContainer.innerHTML = '<p class="text-muted text-center">История анализа пуста</p>';
            return;
        }

        const historyHtml = textHistory.slice(0, 10).map(item => {
            const result = item.result;
            const analysis = result.analysis;
            const score = Math.round((analysis.overall_toxicity_score || 0) * 100);
            const dangerLevel = analysis.danger_level || 'безопасно';
            const colorClass = Utils.getToxicityColor(analysis.overall_toxicity_score, dangerLevel);
            
            return `
                <div class="history-item border-bottom pb-3 mb-3">
                    <div class="row">
                        <div class="col-md-8">
                            <div class="text-truncate mb-1">
                                <strong>Текст:</strong> 
                                <span class="history-text">${Utils.truncateText(result.text, 80)}</span>
                            </div>
                            <small class="text-muted">${Utils.formatDateTime(item.timestamp)}</small>
                        </div>
                        <div class="col-md-4 text-end">
                            <span class="badge ${colorClass}">${dangerLevel}</span>
                            <div class="mt-1">
                                <small class="text-muted">Токсичность: ${score}%</small>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        this.historyContainer.innerHTML = historyHtml;
    }

    clearHistory() {
        if (confirm('Вы уверены, что хотите очистить историю анализа текста?')) {
            // Удаляем только текстовые записи
            window.AIAnalyzer.analysisHistory = window.AIAnalyzer.analysisHistory.filter(
                item => item.type !== 'text'
            );
            HistoryManager.saveHistory();
            this.loadHistory();
            Utils.showNotification('История анализа текста очищена', 'success');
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
    new TextAnalyzer();
});
