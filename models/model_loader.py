#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для загрузки и управления локальными языковыми моделями
"""

import os
import torch
from typing import Dict, Any, Optional, List
from pathlib import Path
import json
import base64
from datetime import datetime

from utils.logger import get_logger

# Попытка импорта различных библиотек для работы с LLM
try:
    from transformers import (
        AutoTokenizer, AutoModelForCausalLM, AutoModelForSequenceClassification,
        pipeline, BitsAndBytesConfig
    )
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    print("⚠️  Transformers не установлен. Используйте: pip install transformers torch")
    TRANSFORMERS_AVAILABLE = False

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    print("⚠️  Ollama не установлен. Используйте: pip install ollama")
    OLLAMA_AVAILABLE = False

try:
    from llama_cpp import Llama
    LLAMA_CPP_AVAILABLE = True
except ImportError:
    print("⚠️  llama-cpp-python не установлен. Используйте: pip install llama-cpp-python")
    LLAMA_CPP_AVAILABLE = False

class LocalLLMLoader:
    """Загрузчик и менеджер локальных языковых моделей"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # Кэш загруженных моделей
        self.loaded_models = {}
        self.loaded_tokenizers = {}
        
        # Конфигурация моделей
        self.model_configs = {
            # Модели для анализа токсичности текста (русский язык)
            'text_toxicity': {
                'huggingface_models': [
                    'cointegrated/rubert-base-cased-conversational',
                    'DeepPavlov/rubert-base-cased-sentence',
                    'sberbank-ai/rugpt3large_based_on_gpt2'
                ],
                'ollama_models': [
                    'llama3.2:3b',
                    'mistral:7b',
                    'gemma2:2b'
                ],
                'gguf_models': [
                    'models/gguf/llama-3.2-3b-instruct-q4_k_m.gguf',
                    'models/gguf/mistral-7b-instruct-v0.3.q4_k_m.gguf'
                ]
            },
            
            # Модели для анализа изображений/видео
            'vision_analysis': {
                'huggingface_models': [
                    'microsoft/DialoGPT-medium',
                    'microsoft/DialoGPT-large'
                ],
                'ollama_models': [
                    'llava:7b',
                    'llava:13b',
                    'bakllava:7b'
                ],
                'gguf_models': [
                    'models/gguf/llava-v1.6-mistral-7b.q4_k_m.gguf'
                ]
            }
        }
        
        # Промпты для различных задач
        self.system_prompts = {
            'toxicity_analysis': """Ты эксперт по анализу токсичности текста. Твоя задача - определить наличие токсичного контента, включая оскорбления, угрозы, расизм, дискриминацию и другие формы вредного контента. Отвечай только на русском языке в формате JSON.""",
            
            'violence_detection': """Ты эксперт по анализу видеоконтента на предмет насилия и агрессивного поведения. Анализируй изображения и описывай признаки драк, буллинга, агрессии или других форм насилия. Отвечай на русском языке в формате JSON."""
        }
        
        self.logger.info("Инициализация загрузчика локальных LLM...")
        self._check_available_backends()
    
    def _check_available_backends(self):
        """Проверка доступных бэкендов для работы с LLM"""
        available_backends = []
        
        if TRANSFORMERS_AVAILABLE:
            available_backends.append("Transformers (HuggingFace)")
        
        if OLLAMA_AVAILABLE:
            try:
                # Проверяем, запущен ли Ollama
                ollama.list()
                available_backends.append("Ollama")
            except Exception:
                self.logger.warning("Ollama установлен, но сервер не запущен")
        
        if LLAMA_CPP_AVAILABLE:
            available_backends.append("llama.cpp")
        
        self.logger.info(f"Доступные бэкенды: {', '.join(available_backends) if available_backends else 'Нет'}")
        
        if not available_backends:
            self.logger.warning("Не найдено ни одного бэкенда для работы с LLM. Будет использоваться базовый анализ.")
    
    def load_text_model(self, model_type: str = 'text_toxicity') -> Optional[Any]:
        """
        Загрузка текстовой модели для анализа
        
        Args:
            model_type: Тип модели ('text_toxicity', 'general_text')
            
        Returns:
            Загруженная модель или None
        """
        if model_type in self.loaded_models:
            return self.loaded_models[model_type]
        
        self.logger.info(f"Загрузка текстовой модели типа: {model_type}")
        
        # Пробуем загрузить через Ollama
        if OLLAMA_AVAILABLE:
            model = self._load_ollama_model(model_type)
            if model:
                self.loaded_models[model_type] = model
                return model
        
        # Пробуем загрузить через Transformers
        if TRANSFORMERS_AVAILABLE:
            model = self._load_transformers_model(model_type)
            if model:
                self.loaded_models[model_type] = model
                return model
        
        # Пробуем загрузить через llama.cpp
        if LLAMA_CPP_AVAILABLE:
            model = self._load_gguf_model(model_type)
            if model:
                self.loaded_models[model_type] = model
                return model
        
        self.logger.error(f"Не удалось загрузить модель типа {model_type}")
        return None
    
    def load_vision_model(self) -> Optional[Any]:
        """Загрузка модели для анализа изображений"""
        return self.load_text_model('vision_analysis')
    
    def _load_ollama_model(self, model_type: str) -> Optional[str]:
        """Загрузка модели через Ollama"""
        if not OLLAMA_AVAILABLE:
            return None
        
        try:
            models_to_try = self.model_configs.get(model_type, {}).get('ollama_models', [])
            
            # Получаем список доступных моделей
            available_models = ollama.list()
            available_model_names = [model['name'] for model in available_models.get('models', [])]
            
            for model_name in models_to_try:
                if model_name in available_model_names:
                    self.logger.info(f"Найдена Ollama модель: {model_name}")
                    return model_name
                else:
                    # Пробуем скачать модель
                    try:
                        self.logger.info(f"Попытка загрузки Ollama модели: {model_name}")
                        ollama.pull(model_name)
                        self.logger.info(f"Успешно загружена Ollama модель: {model_name}")
                        return model_name
                    except Exception as e:
                        self.logger.warning(f"Не удалось загрузить Ollama модель {model_name}: {e}")
                        continue
            
        except Exception as e:
            self.logger.error(f"Ошибка при работе с Ollama: {e}")
        
        return None
    
    def _load_transformers_model(self, model_type: str) -> Optional[Any]:
        """Загрузка модели через Transformers"""
        if not TRANSFORMERS_AVAILABLE:
            return None
        
        try:
            models_to_try = self.model_configs.get(model_type, {}).get('huggingface_models', [])
            
            for model_name in models_to_try:
                try:
                    self.logger.info(f"Попытка загрузки Transformers модели: {model_name}")
                    
                    # Настройка квантизации для экономии памяти
                    quantization_config = None
                    if torch.cuda.is_available():
                        quantization_config = BitsAndBytesConfig(
                            load_in_4bit=True,
                            bnb_4bit_compute_dtype=torch.float16
                        )
                    
                    # Загрузка токенизатора
                    tokenizer = AutoTokenizer.from_pretrained(model_name)
                    self.loaded_tokenizers[model_type] = tokenizer
                    
                    # Загрузка модели
                    if 'gpt' in model_name.lower() or 'llama' in model_name.lower():
                        model = AutoModelForCausalLM.from_pretrained(
                            model_name,
                            quantization_config=quantization_config,
                            device_map="auto" if torch.cuda.is_available() else None,
                            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
                        )
                    else:
                        model = AutoModelForSequenceClassification.from_pretrained(
                            model_name,
                            quantization_config=quantization_config,
                            device_map="auto" if torch.cuda.is_available() else None
                        )
                    
                    self.logger.info(f"Успешно загружена Transformers модель: {model_name}")
                    return {
                        'model': model,
                        'tokenizer': tokenizer,
                        'model_name': model_name,
                        'backend': 'transformers'
                    }
                    
                except Exception as e:
                    self.logger.warning(f"Не удалось загрузить Transformers модель {model_name}: {e}")
                    continue
            
        except Exception as e:
            self.logger.error(f"Ошибка при работе с Transformers: {e}")
        
        return None
    
    def _load_gguf_model(self, model_type: str) -> Optional[Any]:
        """Загрузка GGUF модели через llama.cpp"""
        if not LLAMA_CPP_AVAILABLE:
            return None
        
        try:
            models_to_try = self.model_configs.get(model_type, {}).get('gguf_models', [])
            
            for model_path in models_to_try:
                if os.path.exists(model_path):
                    try:
                        self.logger.info(f"Попытка загрузки GGUF модели: {model_path}")
                        
                        model = Llama(
                            model_path=model_path,
                            n_ctx=2048,  # Размер контекста
                            n_threads=4,  # Количество потоков
                            verbose=False
                        )
                        
                        self.logger.info(f"Успешно загружена GGUF модель: {model_path}")
                        return {
                            'model': model,
                            'model_path': model_path,
                            'backend': 'llama_cpp'
                        }
                        
                    except Exception as e:
                        self.logger.warning(f"Не удалось загрузить GGUF модель {model_path}: {e}")
                        continue
                else:
                    self.logger.warning(f"GGUF модель не найдена: {model_path}")
            
        except Exception as e:
            self.logger.error(f"Ошибка при работе с llama.cpp: {e}")
        
        return None
    
    def generate_text(self, prompt: str, model: Any, max_tokens: int = 500, 
                     temperature: float = 0.7) -> str:
        """
        Генерация текста с помощью загруженной модели
        
        Args:
            prompt: Входной промпт
            model: Загруженная модель
            max_tokens: Максимальное количество токенов
            temperature: Температура генерации
            
        Returns:
            Сгенерированный текст
        """
        try:
            if isinstance(model, str):  # Ollama модель
                return self._generate_with_ollama(prompt, model, max_tokens, temperature)
            elif isinstance(model, dict):
                if model.get('backend') == 'transformers':
                    return self._generate_with_transformers(prompt, model, max_tokens, temperature)
                elif model.get('backend') == 'llama_cpp':
                    return self._generate_with_llama_cpp(prompt, model, max_tokens, temperature)
            
            return "Ошибка: неподдерживаемый тип модели"
            
        except Exception as e:
            self.logger.error(f"Ошибка при генерации текста: {e}")
            return f"Ошибка генерации: {str(e)}"
    
    def _generate_with_ollama(self, prompt: str, model_name: str, 
                            max_tokens: int, temperature: float) -> str:
        """Генерация текста через Ollama"""
        try:
            response = ollama.generate(
                model=model_name,
                prompt=prompt,
                options={
                    'num_predict': max_tokens,
                    'temperature': temperature
                }
            )
            return response.get('response', '')
        except Exception as e:
            self.logger.error(f"Ошибка Ollama генерации: {e}")
            return ""
    
    def _generate_with_transformers(self, prompt: str, model_dict: Dict, 
                                  max_tokens: int, temperature: float) -> str:
        """Генерация текста через Transformers"""
        try:
            model = model_dict['model']
            tokenizer = model_dict['tokenizer']
            
            # Токенизация
            inputs = tokenizer.encode(prompt, return_tensors='pt')
            
            # Генерация
            with torch.no_grad():
                outputs = model.generate(
                    inputs,
                    max_new_tokens=max_tokens,
                    temperature=temperature,
                    do_sample=True,
                    pad_token_id=tokenizer.eos_token_id
                )
            
            # Декодирование
            generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Удаляем исходный промпт из результата
            if generated_text.startswith(prompt):
                generated_text = generated_text[len(prompt):].strip()
            
            return generated_text
            
        except Exception as e:
            self.logger.error(f"Ошибка Transformers генерации: {e}")
            return ""
    
    def _generate_with_llama_cpp(self, prompt: str, model_dict: Dict, 
                               max_tokens: int, temperature: float) -> str:
        """Генерация текста через llama.cpp"""
        try:
            model = model_dict['model']
            
            response = model(
                prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                stop=["</s>", "\n\n"]
            )
            
            return response['choices'][0]['text']
            
        except Exception as e:
            self.logger.error(f"Ошибка llama.cpp генерации: {e}")
            return ""
    
    def analyze_image_with_text(self, image_base64: str, prompt: str, 
                              model: Any) -> str:
        """
        Анализ изображения с текстовым промптом (для vision-language моделей)
        
        Args:
            image_base64: Изображение в формате base64
            prompt: Текстовый промпт для анализа
            model: Загруженная vision-language модель
            
        Returns:
            Результат анализа
        """
        try:
            if isinstance(model, str) and OLLAMA_AVAILABLE:
                # Ollama vision модель
                response = ollama.generate(
                    model=model,
                    prompt=prompt,
                    images=[image_base64]
                )
                return response.get('response', '')
            else:
                # Для других типов моделей используем текстовый анализ
                # В реальном проекте здесь была бы интеграция с vision-language моделями
                return self.generate_text(
                    f"Анализируй изображение и ответь на вопрос: {prompt}",
                    model,
                    max_tokens=500
                )
                
        except Exception as e:
            self.logger.error(f"Ошибка анализа изображения: {e}")
            return f"Ошибка анализа изображения: {str(e)}"
    
    def get_model_info(self) -> Dict[str, Any]:
        """Получение информации о загруженных моделях"""
        info = {
            'loaded_models': list(self.loaded_models.keys()),
            'available_backends': [],
            'model_configs': self.model_configs,
            'timestamp': datetime.now().isoformat()
        }
        
        if TRANSFORMERS_AVAILABLE:
            info['available_backends'].append('transformers')
        if OLLAMA_AVAILABLE:
            info['available_backends'].append('ollama')
        if LLAMA_CPP_AVAILABLE:
            info['available_backends'].append('llama_cpp')
        
        return info
    
    def unload_model(self, model_type: str):
        """Выгрузка модели из памяти"""
        if model_type in self.loaded_models:
            del self.loaded_models[model_type]
            if model_type in self.loaded_tokenizers:
                del self.loaded_tokenizers[model_type]
            
            # Очистка GPU памяти если используется CUDA
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            self.logger.info(f"Модель {model_type} выгружена из памяти")
    
    def unload_all_models(self):
        """Выгрузка всех моделей из памяти"""
        for model_type in list(self.loaded_models.keys()):
            self.unload_model(model_type)
        
        self.logger.info("Все модели выгружены из памяти")
