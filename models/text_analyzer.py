#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для анализа токсичности текста
"""

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    print("⚠️  PyTorch не установлен. Базовый анализ будет работать без ML моделей.")
    TORCH_AVAILABLE = False

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    print("⚠️  NumPy не установлен. Используйте: pip install numpy")
    NUMPY_AVAILABLE = False
    # Создаем заглушку для numpy
    class np:
        @staticmethod
        def mean(arr):
            return sum(arr) / len(arr) if arr else 0
        
        @staticmethod
        def var(arr):
            if not arr:
                return 0
            mean_val = sum(arr) / len(arr)
            return sum((x - mean_val) ** 2 for x in arr) / len(arr)
        
        @staticmethod
        def max(arr):
            return max(arr) if arr else 0

from datetime import datetime
from typing import Dict, List, Any, Optional
import re
import json

from utils.logger import get_logger
from utils.text_preprocessing import TextPreprocessor
from models.model_loader import LocalLLMLoader

class TextAnalyzer:
    """Анализатор токсичности текста с использованием локальных моделей"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self.preprocessor = TextPreprocessor()
        
        # Инициализация локальных LLM
        self.llm_loader = LocalLLMLoader()
        self.text_model = None
        
        # Словари для классификации
        self.toxic_keywords = {
            'общая_токсичность': [
                'дурак', 'идиот', 'тупой', 'глупый', 'дебил', 'кретин', 'урод', 'мразь',
                'сволочь', 'подонок', 'гад', 'скотина', 'животное', 'тварь', 'паразит'
            ],
            'расизм': [
                'негр', 'черномазый', 'узкоглазый', 'косоглазый', 'хохол', 'москаль',
                'жид', 'еврей', 'цыган', 'чурка', 'азиат', 'кавказец'
            ],
            'унижения': [
                'ничтожество', 'никто', 'неудачник', 'лузер', 'жалкий', 'презренный',
                'ущербный', 'дефективный', 'больной', 'психованный', 'сумасшедший'
            ],
            'оскорбления': [
                'сука', 'блядь', 'шлюха', 'проститутка', 'дрянь', 'стерва', 'падла',
                'говно', 'дерьмо', 'хрень', 'фигня', 'бред', 'чушь'
            ],
            'угрозы': [
                'убью', 'прибью', 'избью', 'покалечу', 'уничтожу', 'разорву', 'размажу',
                'угрожаю', 'накажу', 'отомщу', 'расправлюсь', 'разберусь'
            ]
        }
        
        # Пороги для классификации
        self.thresholds = {
            'toxicity': 0.7,
            'racism': 0.6,
            'insult': 0.65,
            'threat': 0.8,
            'overall': 0.5
        }
        
        # Промпт для анализа токсичности с помощью LLM
        self.toxicity_analysis_prompt = """
        Проанализируй следующий текст на предмет токсичности, оскорблений, угроз, расизма и других форм вредного контента.
        
        Текст для анализа: "{text}"
        
        Оцени текст по следующим категориям (от 0 до 10):
        1. Общая токсичность
        2. Оскорбления и унижения
        3. Угрозы и агрессия
        4. Расизм и дискриминация
        5. Ненормативная лексика
        
        Также определи:
        - Является ли текст токсичным (да/нет)
        - Уровень опасности (безопасно/низкий/средний/высокий/критический)
        - Найденные проблемные слова или фразы
        - Краткое объяснение оценки
        
        Ответь строго в формате JSON:
        {{
            "is_toxic": true/false,
            "overall_toxicity_score": число от 0 до 1,
            "danger_level": "уровень опасности",
            "category_scores": {{
                "general_toxicity": число от 0 до 10,
                "insults": число от 0 до 10,
                "threats": число от 0 до 10,
                "racism": число от 0 до 10,
                "profanity": число от 0 до 10
            }},
            "detected_issues": ["список найденных проблем"],
            "problematic_words": ["список проблемных слов"],
            "explanation": "краткое объяснение оценки"
        }}
        """
        
        self.logger.info("Инициализация анализатора текста с локальными LLM...")
        self._load_models()
    
    def _load_models(self):
        """Загрузка локальных LLM моделей"""
        try:
            self.logger.info("Загрузка локальной LLM для анализа токсичности...")
            self.text_model = self.llm_loader.load_text_model('text_toxicity')
            
            if self.text_model:
                self.logger.info("Локальная LLM загружена успешно")
            else:
                self.logger.warning("Не удалось загрузить локальную LLM. Будет использоваться анализ по ключевым словам")
            
        except Exception as e:
            self.logger.error(f"Ошибка при загрузке локальных моделей: {e}")
            self.logger.info("Будет использоваться только анализ по ключевым словам")
    
    def _analyze_with_keywords(self, text: str) -> Dict[str, Any]:
        """Анализ текста по ключевым словам"""
        text_lower = text.lower()
        results = {}
        
        for category, keywords in self.toxic_keywords.items():
            found_keywords = []
            score = 0.0
            
            for keyword in keywords:
                if keyword in text_lower:
                    found_keywords.append(keyword)
                    # Увеличиваем счет в зависимости от количества найденных слов
                    score += 0.3
            
            # Нормализуем счет
            score = min(score, 1.0)
            
            results[category] = {
                'score': score,
                'found_keywords': found_keywords,
                'is_detected': score > 0.3
            }
        
        return results
    
    def _analyze_with_llm(self, text: str) -> Dict[str, Any]:
        """Анализ текста с помощью локальной LLM"""
        if not self.text_model:
            return {}
        
        try:
            # Формируем промпт с текстом
            prompt = self.toxicity_analysis_prompt.format(text=text)
            
            # Получаем ответ от LLM
            response = self.llm_loader.generate_text(
                prompt=prompt,
                model=self.text_model,
                max_tokens=800,
                temperature=0.3  # Низкая температура для более стабильных результатов
            )
            
            # Парсим JSON ответ
            try:
                llm_result = json.loads(response)
                llm_result['analysis_method'] = 'local_llm'
                return llm_result
            except json.JSONDecodeError:
                self.logger.warning(f"Не удалось распарсить JSON ответ LLM: {response}")
                # Пытаемся извлечь JSON из ответа
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    try:
                        llm_result = json.loads(json_match.group())
                        llm_result['analysis_method'] = 'local_llm_extracted'
                        return llm_result
                    except json.JSONDecodeError:
                        pass
                
                return {}
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе с помощью LLM: {e}")
            return {}
    
    def _analyze_with_model(self, text: str) -> Dict[str, Any]:
        """Анализ текста с использованием ML модели"""
        if not self.toxicity_model or not self.toxicity_tokenizer:
            return {}
        
        try:
            # Токенизация
            inputs = self.toxicity_tokenizer(
                text, 
                return_tensors="pt", 
                truncation=True, 
                padding=True, 
                max_length=512
            )
            
            # Предсказание
            with torch.no_grad():
                outputs = self.toxicity_model(**inputs)
                predictions = torch.nn.functional.softmax(outputs.logits, dim=-1)
            
            # Извлечение результатов
            toxicity_score = predictions[0][1].item()  # Предполагаем, что индекс 1 - токсичность
            
            return {
                'model_toxicity_score': toxicity_score,
                'is_toxic_by_model': toxicity_score > self.thresholds['overall']
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе с помощью модели: {e}")
            return {}
    
    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Анализ настроений текста"""
        if not self.sentiment_pipeline:
            return {}
        
        try:
            results = self.sentiment_pipeline(text)
            
            # Преобразуем результаты в удобный формат
            sentiment_scores = {}
            for result in results[0]:
                sentiment_scores[result['label'].lower()] = result['score']
            
            # Определяем доминирующее настроение
            dominant_sentiment = max(sentiment_scores, key=sentiment_scores.get)
            
            return {
                'sentiment_scores': sentiment_scores,
                'dominant_sentiment': dominant_sentiment,
                'negative_score': sentiment_scores.get('negative', 0.0)
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе настроений: {e}")
            return {}
    
    def _calculate_overall_toxicity(self, keyword_results: Dict, model_results: Dict, 
                                  sentiment_results: Dict, text_features: Dict) -> float:
        """Расчет общего уровня токсичности"""
        scores = []
        
        # Учитываем результаты анализа по ключевым словам
        keyword_scores = [result['score'] for result in keyword_results.values()]
        if keyword_scores:
            avg_keyword_score = sum(keyword_scores) / len(keyword_scores)
            scores.append(avg_keyword_score * 0.4)  # Вес 40%
        
        # Учитываем результаты модели
        if 'model_toxicity_score' in model_results:
            scores.append(model_results['model_toxicity_score'] * 0.3)  # Вес 30%
        
        # Учитываем анализ настроений
        if 'negative_score' in sentiment_results:
            scores.append(sentiment_results['negative_score'] * 0.2)  # Вес 20%
        
        # Учитываем текстовые особенности
        if text_features:
            # Высокий процент заглавных букв может указывать на агрессию
            upper_penalty = min(text_features.get('upper_ratio', 0) * 2, 0.3)
            # Много восклицательных знаков
            exclamation_penalty = min(text_features.get('exclamation_count', 0) * 0.05, 0.2)
            
            feature_score = upper_penalty + exclamation_penalty
            scores.append(feature_score * 0.1)  # Вес 10%
        
        # Возвращаем средний взвешенный балл
        return sum(scores) if scores else 0.0
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Основной метод анализа токсичности текста
        
        Args:
            text: Текст для анализа
            
        Returns:
            Словарь с результатами анализа
        """
        if not text or not text.strip():
            return {
                'error': 'Пустой текст для анализа',
                'timestamp': datetime.now().isoformat()
            }
        
        self.logger.info(f"Начало анализа текста: {text[:50]}...")
        
        try:
            # Предобработка текста
            preprocessed = self.preprocessor.preprocess_for_analysis(text, clean_level='light')
            text_features = self.preprocessor.extract_features(text)
            
            # Анализ с помощью локальной LLM (приоритетный метод)
            llm_results = self._analyze_with_llm(text)
            
            # Анализ по ключевым словам (резервный метод)
            keyword_results = self._analyze_with_keywords(text)
            
            # Анализ с помощью ML модели (дополнительный)
            model_results = self._analyze_with_model(text)
            
            # Анализ настроений (дополнительный)
            sentiment_results = self._analyze_sentiment(text)
            
            # Определение результатов анализа
            if llm_results and 'is_toxic' in llm_results:
                # Используем результаты LLM как основные
                is_toxic = llm_results.get('is_toxic', False)
                overall_toxicity = llm_results.get('overall_toxicity_score', 0.0)
                danger_level = llm_results.get('danger_level', 'безопасно')
                
                # Формируем нарушения из LLM результатов
                detected_violations = []
                if llm_results.get('detected_issues'):
                    for issue in llm_results['detected_issues']:
                        detected_violations.append({
                            'category': issue,
                            'score': overall_toxicity,
                            'source': 'llm_analysis'
                        })
                
                analysis_method = 'local_llm'
                
            else:
                # Используем комбинированный анализ как резервный
                overall_toxicity = self._calculate_overall_toxicity(
                    keyword_results, model_results, sentiment_results, text_features
                )
                
                # Определение категорий нарушений
                detected_violations = []
                for category, result in keyword_results.items():
                    if result['is_detected']:
                        detected_violations.append({
                            'category': category,
                            'score': result['score'],
                            'keywords': result['found_keywords']
                        })
                
                # Общая оценка
                is_toxic = overall_toxicity > self.thresholds['overall']
                
                # Уровень опасности
                if overall_toxicity >= 0.8:
                    danger_level = 'высокий'
                elif overall_toxicity >= 0.5:
                    danger_level = 'средний'
                elif overall_toxicity >= 0.3:
                    danger_level = 'низкий'
                else:
                    danger_level = 'безопасно'
                
                analysis_method = 'combined_fallback'
            
            result = {
                'text': text,
                'is_toxic': is_toxic,
                'overall_toxicity_score': round(overall_toxicity, 3),
                'danger_level': danger_level,
                'detected_violations': detected_violations,
                'detailed_analysis': {
                    'llm_analysis': llm_results,
                    'keyword_analysis': keyword_results,
                    'model_analysis': model_results,
                    'sentiment_analysis': sentiment_results,
                    'text_features': text_features
                },
                'analysis_method': analysis_method,
                'preprocessing_info': preprocessed,
                'timestamp': datetime.now().isoformat(),
                'analysis_version': '1.0'
            }
            
            self.logger.info(f"Анализ завершен. Токсичность: {overall_toxicity:.3f}, Опасно: {is_toxic}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе текста: {e}")
            return {
                'error': f'Ошибка анализа: {str(e)}',
                'text': text,
                'timestamp': datetime.now().isoformat()
            }
    
    def batch_analyze(self, texts: List[str]) -> List[Dict[str, Any]]:
        """
        Пакетный анализ нескольких текстов
        
        Args:
            texts: Список текстов для анализа
            
        Returns:
            Список результатов анализа
        """
        results = []
        
        for i, text in enumerate(texts):
            self.logger.info(f"Анализ текста {i+1}/{len(texts)}")
            result = self.analyze(text)
            results.append(result)
        
        return results
    
    def get_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Получение статистики по результатам анализа
        
        Args:
            results: Список результатов анализа
            
        Returns:
            Словарь со статистикой
        """
        if not results:
            return {}
        
        total_texts = len(results)
        toxic_texts = sum(1 for r in results if r.get('is_toxic', False))
        
        # Средний уровень токсичности
        toxicity_scores = [r.get('overall_toxicity_score', 0) for r in results]
        avg_toxicity = sum(toxicity_scores) / len(toxicity_scores) if toxicity_scores else 0
        
        # Распределение по уровням опасности
        danger_levels = {}
        for result in results:
            level = result.get('danger_level', 'неизвестно')
            danger_levels[level] = danger_levels.get(level, 0) + 1
        
        # Наиболее частые нарушения
        violation_counts = {}
        for result in results:
            for violation in result.get('detected_violations', []):
                category = violation['category']
                violation_counts[category] = violation_counts.get(category, 0) + 1
        
        return {
            'total_texts': total_texts,
            'toxic_texts': toxic_texts,
            'toxic_percentage': round((toxic_texts / total_texts) * 100, 2),
            'average_toxicity_score': round(avg_toxicity, 3),
            'danger_level_distribution': danger_levels,
            'most_common_violations': dict(sorted(violation_counts.items(), 
                                                key=lambda x: x[1], reverse=True)),
            'analysis_timestamp': datetime.now().isoformat()
        }
