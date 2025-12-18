#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для предобработки текста
"""

import re
import string
from typing import List, Dict, Any

class TextPreprocessor:
    """Класс для предобработки текста перед анализом"""
    
    def __init__(self):
        # Паттерны для очистки текста
        self.url_pattern = re.compile(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+')
        self.email_pattern = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        self.phone_pattern = re.compile(r'[\+]?[1-9]?[0-9]{7,14}')
        self.mention_pattern = re.compile(r'@[A-Za-z0-9_]+')
        self.hashtag_pattern = re.compile(r'#[A-Za-z0-9_]+')
        
        # Список стоп-слов для русского языка (базовый)
        self.stop_words = {
            'и', 'в', 'во', 'не', 'что', 'он', 'на', 'я', 'с', 'со', 'как', 'а', 'то', 'все', 'она', 'так',
            'его', 'но', 'да', 'ты', 'к', 'у', 'же', 'вы', 'за', 'бы', 'по', 'только', 'ее', 'мне', 'было',
            'вот', 'от', 'меня', 'еще', 'нет', 'о', 'из', 'ему', 'теперь', 'когда', 'даже', 'ну', 'вдруг',
            'ли', 'если', 'уже', 'или', 'ни', 'быть', 'был', 'него', 'до', 'вас', 'нибудь', 'опять', 'уж',
            'вам', 'ведь', 'там', 'потом', 'себя', 'ничего', 'ей', 'может', 'они', 'тут', 'где', 'есть',
            'надо', 'ней', 'для', 'мы', 'тебя', 'их', 'чем', 'была', 'сам', 'чтоб', 'без', 'будто', 'чего',
            'раз', 'тоже', 'себе', 'под', 'будет', 'ж', 'тогда', 'кто', 'этот', 'того', 'потому', 'этого',
            'какой', 'совсем', 'ним', 'здесь', 'этом', 'один', 'почти', 'мой', 'тем', 'чтобы', 'нее', 'сейчас',
            'были', 'куда', 'зачем', 'всех', 'никогда', 'можно', 'при', 'наконец', 'два', 'об', 'другой', 'хоть',
            'после', 'над', 'больше', 'тот', 'через', 'эти', 'нас', 'про', 'всего', 'них', 'какая', 'много',
            'разве', 'три', 'эту', 'моя', 'впрочем', 'хорошо', 'свою', 'этой', 'перед', 'иногда', 'лучше', 'чуть',
            'том', 'нельзя', 'такой', 'им', 'более', 'всегда', 'конечно', 'всю', 'между'
        }
    
    def clean_text(self, text: str, remove_urls: bool = True, remove_emails: bool = True, 
                   remove_phones: bool = True, remove_mentions: bool = True, 
                   remove_hashtags: bool = False) -> str:
        """
        Очистка текста от различных элементов
        
        Args:
            text: Исходный текст
            remove_urls: Удалить URL
            remove_emails: Удалить email адреса
            remove_phones: Удалить номера телефонов
            remove_mentions: Удалить упоминания (@username)
            remove_hashtags: Удалить хештеги
            
        Returns:
            Очищенный текст
        """
        if not text:
            return ""
        
        cleaned_text = text
        
        # Удаление различных элементов
        if remove_urls:
            cleaned_text = self.url_pattern.sub('', cleaned_text)
        
        if remove_emails:
            cleaned_text = self.email_pattern.sub('', cleaned_text)
        
        if remove_phones:
            cleaned_text = self.phone_pattern.sub('', cleaned_text)
        
        if remove_mentions:
            cleaned_text = self.mention_pattern.sub('', cleaned_text)
        
        if remove_hashtags:
            cleaned_text = self.hashtag_pattern.sub('', cleaned_text)
        
        # Удаление лишних пробелов
        cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
        
        return cleaned_text
    
    def normalize_text(self, text: str, lowercase: bool = True, 
                      remove_punctuation: bool = False, 
                      remove_digits: bool = False) -> str:
        """
        Нормализация текста
        
        Args:
            text: Исходный текст
            lowercase: Привести к нижнему регистру
            remove_punctuation: Удалить пунктуацию
            remove_digits: Удалить цифры
            
        Returns:
            Нормализованный текст
        """
        if not text:
            return ""
        
        normalized_text = text
        
        if lowercase:
            normalized_text = normalized_text.lower()
        
        if remove_punctuation:
            normalized_text = normalized_text.translate(str.maketrans('', '', string.punctuation))
        
        if remove_digits:
            normalized_text = re.sub(r'\d+', '', normalized_text)
        
        # Удаление лишних пробелов
        normalized_text = re.sub(r'\s+', ' ', normalized_text).strip()
        
        return normalized_text
    
    def remove_stop_words(self, text: str) -> str:
        """
        Удаление стоп-слов из текста
        
        Args:
            text: Исходный текст
            
        Returns:
            Текст без стоп-слов
        """
        if not text:
            return ""
        
        words = text.split()
        filtered_words = [word for word in words if word.lower() not in self.stop_words]
        
        return ' '.join(filtered_words)
    
    def preprocess_for_analysis(self, text: str, 
                               clean_level: str = 'medium') -> Dict[str, Any]:
        """
        Комплексная предобработка текста для анализа
        
        Args:
            text: Исходный текст
            clean_level: Уровень очистки ('light', 'medium', 'heavy')
            
        Returns:
            Словарь с результатами предобработки
        """
        if not text:
            return {
                'original': '',
                'cleaned': '',
                'normalized': '',
                'without_stopwords': '',
                'word_count': 0,
                'char_count': 0,
                'preprocessing_level': clean_level
            }
        
        original_text = text
        
        # Уровни очистки
        if clean_level == 'light':
            # Минимальная очистка - только лишние пробелы
            cleaned_text = re.sub(r'\s+', ' ', text).strip()
            normalized_text = cleaned_text
            
        elif clean_level == 'medium':
            # Средняя очистка - удаление URL, email, лишних символов
            cleaned_text = self.clean_text(text, remove_hashtags=False)
            normalized_text = self.normalize_text(cleaned_text, lowercase=False, 
                                                remove_punctuation=False)
            
        elif clean_level == 'heavy':
            # Глубокая очистка - все возможные преобразования
            cleaned_text = self.clean_text(text, remove_hashtags=True)
            normalized_text = self.normalize_text(cleaned_text, lowercase=True, 
                                                remove_punctuation=True, 
                                                remove_digits=True)
        else:
            # По умолчанию - средний уровень
            cleaned_text = self.clean_text(text, remove_hashtags=False)
            normalized_text = self.normalize_text(cleaned_text, lowercase=False, 
                                                remove_punctuation=False)
        
        # Удаление стоп-слов (опционально для анализа токсичности)
        without_stopwords = self.remove_stop_words(normalized_text)
        
        return {
            'original': original_text,
            'cleaned': cleaned_text,
            'normalized': normalized_text,
            'without_stopwords': without_stopwords,
            'word_count': len(normalized_text.split()),
            'char_count': len(normalized_text),
            'preprocessing_level': clean_level
        }
    
    def extract_features(self, text: str) -> Dict[str, Any]:
        """
        Извлечение дополнительных признаков из текста
        
        Args:
            text: Исходный текст
            
        Returns:
            Словарь с признаками текста
        """
        if not text:
            return {}
        
        # Базовые статистики
        word_count = len(text.split())
        char_count = len(text)
        sentence_count = len(re.split(r'[.!?]+', text))
        
        # Подсчет заглавных букв
        upper_count = sum(1 for c in text if c.isupper())
        upper_ratio = upper_count / char_count if char_count > 0 else 0
        
        # Подсчет знаков препинания
        punct_count = sum(1 for c in text if c in string.punctuation)
        punct_ratio = punct_count / char_count if char_count > 0 else 0
        
        # Подсчет восклицательных знаков
        exclamation_count = text.count('!')
        
        # Подсчет вопросительных знаков
        question_count = text.count('?')
        
        # Средняя длина слов
        words = text.split()
        avg_word_length = sum(len(word) for word in words) / len(words) if words else 0
        
        return {
            'word_count': word_count,
            'char_count': char_count,
            'sentence_count': sentence_count,
            'upper_count': upper_count,
            'upper_ratio': upper_ratio,
            'punct_count': punct_count,
            'punct_ratio': punct_ratio,
            'exclamation_count': exclamation_count,
            'question_count': question_count,
            'avg_word_length': avg_word_length,
            'has_urls': bool(self.url_pattern.search(text)),
            'has_emails': bool(self.email_pattern.search(text)),
            'has_mentions': bool(self.mention_pattern.search(text)),
            'has_hashtags': bool(self.hashtag_pattern.search(text))
        }
