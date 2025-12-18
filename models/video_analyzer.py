#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Модуль для анализа видео на предмет агрессивного поведения с использованием локальных LLM
"""

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    print("⚠️  OpenCV не установлен. Анализ видео будет недоступен. Используйте: pip install opencv-python")
    CV2_AVAILABLE = False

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
        def sqrt(x):
            return x ** 0.5

from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple, Optional
import os
import tempfile
from pathlib import Path
import base64
import json

from utils.logger import get_logger
from models.model_loader import LocalLLMLoader

class VideoAnalyzer:
    """Анализатор видео для выявления драк, буллинга и агрессивного поведения с использованием локальных LLM"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # Инициализация локальной LLM для анализа видео
        self.llm_loader = LocalLLMLoader()
        self.vision_model = None
        self.text_model = None
        
        # Инициализация детекторов OpenCV
        self.face_cascade = None
        self.body_cascade = None
        self.motion_detector = None
        
        # Параметры анализа
        self.frame_skip = 10  # Анализировать каждый 10-й кадр для оптимизации
        self.max_frames_for_llm = 20  # Максимум кадров для отправки в LLM
        self.violence_threshold = 0.6
        
        # Промпты для анализа
        self.violence_analysis_prompt = """
        Проанализируй данное изображение/кадр из видео на предмет агрессивного поведения, драк, буллинга или насилия.
        
        Обрати внимание на:
        1. Позы людей (агрессивные жесты, удары, захваты)
        2. Выражения лиц (гнев, агрессия, страх)
        3. Взаимодействие между людьми (конфликты, драки)
        4. Окружающую обстановку (разрушения, беспорядок)
        5. Количество людей и их поведение
        
        Оцени уровень агрессии по шкале от 0 до 10, где:
        0-2: Спокойная обстановка, нет признаков агрессии
        3-4: Легкое напряжение, возможный конфликт
        5-6: Явные признаки конфликта, словесная агрессия
        7-8: Физическая агрессия, драка, буллинг
        9-10: Серьезное насилие, опасная ситуация
        
        Ответь в формате JSON:
        {
            "violence_level": число от 0 до 10,
            "detected_behaviors": ["список обнаруженных типов поведения"],
            "people_count": количество людей в кадре,
            "description": "краткое описание происходящего",
            "risk_factors": ["список факторов риска"],
            "is_violent": true/false
        }
        """
        
        self.scene_analysis_prompt = """
        Проанализируй последовательность кадров из видео и определи общий контекст происходящего.
        
        Описания кадров: {frame_descriptions}
        
        На основе анализа всех кадров определи:
        1. Общий тип события (драка, буллинг, спор, игра, спорт, обычное общение)
        2. Эскалацию конфликта (усиливается ли агрессия со временем)
        3. Участников (количество, роли - агрессор, жертва, наблюдатели)
        4. Серьезность ситуации
        
        Ответь в формате JSON:
        {
            "event_type": "тип события",
            "overall_violence_score": число от 0 до 1,
            "escalation_detected": true/false,
            "participant_analysis": {
                "total_people": число,
                "aggressors": число,
                "victims": число,
                "bystanders": число
            },
            "timeline_analysis": "описание развития событий",
            "final_assessment": "итоговая оценка опасности ситуации"
        }
        """
        
        self.logger.info("Инициализация анализатора видео с локальными LLM...")
        self._load_models()
    
    def _load_models(self):
        """Загрузка локальных моделей"""
        try:
            # Загрузка локальной vision-language модели
            self.logger.info("Загрузка локальной vision-language модели...")
            self.vision_model = self.llm_loader.load_vision_model()
            
            # Загрузка текстовой модели для анализа
            self.logger.info("Загрузка локальной текстовой модели...")
            self.text_model = self.llm_loader.load_text_model()
            
            # Загрузка детекторов OpenCV как вспомогательных инструментов
            self._load_opencv_detectors()
            
        except Exception as e:
            self.logger.error(f"Ошибка при загрузке моделей: {e}")
            self.logger.info("Будет использоваться базовый анализ без LLM")
    
    def _load_opencv_detectors(self):
        """Загрузка детекторов OpenCV как вспомогательных инструментов"""
        try:
            face_cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            if os.path.exists(face_cascade_path):
                self.face_cascade = cv2.CascadeClassifier(face_cascade_path)
                self.logger.info("Детектор лиц загружен")
            
            body_cascade_path = cv2.data.haarcascades + 'haarcascade_fullbody.xml'
            if os.path.exists(body_cascade_path):
                self.body_cascade = cv2.CascadeClassifier(body_cascade_path)
                self.logger.info("Детектор тел загружен")
            
            self.motion_detector = cv2.createBackgroundSubtractorMOG2(
                detectShadows=True, varThreshold=50
            )
            
        except Exception as e:
            self.logger.error(f"Ошибка при загрузке OpenCV детекторов: {e}")
    
    def _extract_key_frames(self, video_path: str) -> List[Tuple[np.ndarray, float]]:
        """
        Извлечение ключевых кадров из видео для анализа LLM
        
        Args:
            video_path: Путь к видео файлу
            
        Returns:
            Список кортежей (кадр, временная_метка)
        """
        frames_with_timestamps = []
        
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                raise ValueError(f"Не удалось открыть видео: {video_path}")
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Определяем интервал для извлечения кадров
            if total_frames > self.max_frames_for_llm:
                step = total_frames // self.max_frames_for_llm
            else:
                step = max(1, total_frames // 10)
            
            frame_count = 0
            prev_frame = None
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % step == 0:
                    # Изменяем размер для оптимизации
                    height, width = frame.shape[:2]
                    if width > 640:
                        scale = 640 / width
                        new_width = 640
                        new_height = int(height * scale)
                        frame = cv2.resize(frame, (new_width, new_height))
                    
                    # Вычисляем временную метку
                    timestamp = frame_count / fps if fps > 0 else frame_count
                    
                    # Проверяем на значительные изменения (детекция движения)
                    if prev_frame is not None:
                        diff = cv2.absdiff(
                            cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY),
                            cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
                        )
                        motion_score = np.mean(diff)
                        
                        # Добавляем кадр если есть значительное движение или это первый кадр
                        if motion_score > 10 or len(frames_with_timestamps) == 0:
                            frames_with_timestamps.append((frame.copy(), timestamp))
                    else:
                        frames_with_timestamps.append((frame.copy(), timestamp))
                    
                    prev_frame = frame.copy()
                    
                    if len(frames_with_timestamps) >= self.max_frames_for_llm:
                        break
                
                frame_count += 1
            
            cap.release()
            self.logger.info(f"Извлечено {len(frames_with_timestamps)} ключевых кадров")
            
        except Exception as e:
            self.logger.error(f"Ошибка при извлечении кадров: {e}")
        
        return frames_with_timestamps
    
    def _frame_to_base64(self, frame: np.ndarray) -> str:
        """Конвертация кадра в base64 для отправки в LLM"""
        try:
            _, buffer = cv2.imencode('.jpg', frame)
            frame_base64 = base64.b64encode(buffer).decode('utf-8')
            return frame_base64
        except Exception as e:
            self.logger.error(f"Ошибка конвертации кадра в base64: {e}")
            return ""
    
    def _analyze_frame_with_llm(self, frame: np.ndarray, timestamp: float) -> Dict[str, Any]:
        """
        Анализ отдельного кадра с помощью локальной LLM
        
        Args:
            frame: Кадр для анализа
            timestamp: Временная метка кадра
            
        Returns:
            Результат анализа кадра
        """
        if not self.vision_model:
            return self._fallback_frame_analysis(frame, timestamp)
        
        try:
            # Конвертируем кадр в base64
            frame_base64 = self._frame_to_base64(frame)
            if not frame_base64:
                return self._fallback_frame_analysis(frame, timestamp)
            
            # Отправляем запрос к локальной vision-language модели
            response = self.llm_loader.analyze_image_with_text(
                image_base64=frame_base64,
                prompt=self.violence_analysis_prompt,
                model=self.vision_model
            )
            
            # Парсим JSON ответ
            try:
                analysis_result = json.loads(response)
                analysis_result['timestamp'] = timestamp
                analysis_result['analysis_method'] = 'llm_vision'
                return analysis_result
            except json.JSONDecodeError:
                self.logger.warning(f"Не удалось распарсить JSON ответ LLM: {response}")
                return self._fallback_frame_analysis(frame, timestamp)
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе кадра с LLM: {e}")
            return self._fallback_frame_analysis(frame, timestamp)
    
    def _fallback_frame_analysis(self, frame: np.ndarray, timestamp: float) -> Dict[str, Any]:
        """Резервный анализ кадра без LLM"""
        try:
            # Базовый анализ с OpenCV
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Детекция людей
            people_count = 0
            if self.face_cascade:
                faces = self.face_cascade.detectMultiScale(gray, 1.1, 5)
                people_count = len(faces)
            
            # Простая оценка на основе движения и количества людей
            violence_level = 0
            if people_count > 3:
                violence_level += 2
            if people_count > 6:
                violence_level += 3
            
            # Анализ яркости и контраста (может указывать на хаос)
            brightness = np.mean(gray)
            contrast = np.std(gray)
            
            if contrast > 60:  # Высокий контраст может указывать на движение
                violence_level += 1
            
            is_violent = violence_level >= 5
            
            return {
                'violence_level': violence_level,
                'detected_behaviors': ['crowd_behavior'] if people_count > 3 else [],
                'people_count': people_count,
                'description': f'Обнаружено {people_count} человек в кадре',
                'risk_factors': ['multiple_people'] if people_count > 3 else [],
                'is_violent': is_violent,
                'timestamp': timestamp,
                'analysis_method': 'opencv_fallback'
            }
            
        except Exception as e:
            self.logger.error(f"Ошибка в резервном анализе: {e}")
            return {
                'violence_level': 0,
                'detected_behaviors': [],
                'people_count': 0,
                'description': 'Ошибка анализа',
                'risk_factors': [],
                'is_violent': False,
                'timestamp': timestamp,
                'analysis_method': 'error'
            }
    
    def _analyze_video_sequence_with_llm(self, frame_analyses: List[Dict]) -> Dict[str, Any]:
        """
        Анализ последовательности кадров с помощью текстовой LLM
        
        Args:
            frame_analyses: Список результатов анализа отдельных кадров
            
        Returns:
            Общий анализ видео
        """
        if not self.text_model or not frame_analyses:
            return self._fallback_sequence_analysis(frame_analyses)
        
        try:
            # Подготавливаем описания кадров для LLM
            frame_descriptions = []
            for i, analysis in enumerate(frame_analyses):
                desc = f"Кадр {i+1} (время {analysis.get('timestamp', 0):.1f}с): "
                desc += f"Уровень агрессии: {analysis.get('violence_level', 0)}/10, "
                desc += f"Людей: {analysis.get('people_count', 0)}, "
                desc += f"Описание: {analysis.get('description', 'нет данных')}"
                frame_descriptions.append(desc)
            
            # Формируем промпт с описаниями кадров
            prompt = self.scene_analysis_prompt.format(
                frame_descriptions='\n'.join(frame_descriptions)
            )
            
            # Отправляем запрос к текстовой LLM
            response = self.llm_loader.generate_text(
                prompt=prompt,
                model=self.text_model,
                max_tokens=1000
            )
            
            # Парсим JSON ответ
            try:
                sequence_analysis = json.loads(response)
                sequence_analysis['analysis_method'] = 'llm_text'
                return sequence_analysis
            except json.JSONDecodeError:
                self.logger.warning(f"Не удалось распарсить JSON ответ LLM: {response}")
                return self._fallback_sequence_analysis(frame_analyses)
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе последовательности с LLM: {e}")
            return self._fallback_sequence_analysis(frame_analyses)
    
    def _fallback_sequence_analysis(self, frame_analyses: List[Dict]) -> Dict[str, Any]:
        """Резервный анализ последовательности без LLM"""
        if not frame_analyses:
            return {
                'event_type': 'unknown',
                'overall_violence_score': 0.0,
                'escalation_detected': False,
                'participant_analysis': {
                    'total_people': 0,
                    'aggressors': 0,
                    'victims': 0,
                    'bystanders': 0
                },
                'timeline_analysis': 'Недостаточно данных для анализа',
                'final_assessment': 'Не удалось определить',
                'analysis_method': 'fallback'
            }
        
        # Базовый анализ на основе статистики кадров
        violence_levels = [a.get('violence_level', 0) for a in frame_analyses]
        people_counts = [a.get('people_count', 0) for a in frame_analyses]
        
        avg_violence = np.mean(violence_levels) if violence_levels else 0
        max_violence = max(violence_levels) if violence_levels else 0
        avg_people = np.mean(people_counts) if people_counts else 0
        
        # Определение эскалации
        escalation_detected = False
        if len(violence_levels) > 1:
            # Проверяем, растет ли уровень агрессии
            first_half = violence_levels[:len(violence_levels)//2]
            second_half = violence_levels[len(violence_levels)//2:]
            if np.mean(second_half) > np.mean(first_half) + 1:
                escalation_detected = True
        
        # Определение типа события
        event_type = 'normal_activity'
        if max_violence >= 7:
            event_type = 'fight'
        elif max_violence >= 5:
            event_type = 'conflict'
        elif avg_people > 5:
            event_type = 'crowd_gathering'
        
        return {
            'event_type': event_type,
            'overall_violence_score': min(avg_violence / 10, 1.0),
            'escalation_detected': escalation_detected,
            'participant_analysis': {
                'total_people': int(avg_people),
                'aggressors': max(1, int(avg_people * 0.2)) if avg_violence > 5 else 0,
                'victims': max(1, int(avg_people * 0.1)) if avg_violence > 6 else 0,
                'bystanders': max(0, int(avg_people * 0.7))
            },
            'timeline_analysis': f'Средний уровень агрессии: {avg_violence:.1f}/10, максимальный: {max_violence}/10',
            'final_assessment': 'Высокий риск' if max_violence >= 7 else 'Средний риск' if max_violence >= 4 else 'Низкий риск',
            'analysis_method': 'statistical_fallback'
        }
    
    def analyze(self, video_path: str) -> Dict[str, Any]:
        """
        Основной метод анализа видео с использованием локальных LLM
        
        Args:
            video_path: Путь к видео файлу
            
        Returns:
            Результаты анализа видео
        """
        if not os.path.exists(video_path):
            return {
                'error': f'Видео файл не найден: {video_path}',
                'timestamp': datetime.now().isoformat()
            }
        
        self.logger.info(f"Начало анализа видео с LLM: {video_path}")
        
        try:
            # Извлечение ключевых кадров
            frames_with_timestamps = self._extract_key_frames(video_path)
            
            if not frames_with_timestamps:
                return {
                    'error': 'Не удалось извлечь кадры из видео',
                    'timestamp': datetime.now().isoformat()
                }
            
            # Анализ каждого кадра с помощью LLM
            frame_analyses = []
            for i, (frame, timestamp) in enumerate(frames_with_timestamps):
                self.logger.info(f"Анализ кадра {i+1}/{len(frames_with_timestamps)} (время: {timestamp:.1f}с)")
                
                frame_analysis = self._analyze_frame_with_llm(frame, timestamp)
                frame_analyses.append(frame_analysis)
            
            # Анализ всей последовательности
            sequence_analysis = self._analyze_video_sequence_with_llm(frame_analyses)
            
            # Формирование итогового результата
            overall_violence_score = sequence_analysis.get('overall_violence_score', 0)
            is_violent = overall_violence_score > 0.6
            
            # Определение уровня опасности
            if overall_violence_score >= 0.8:
                danger_level = 'критический'
            elif overall_violence_score >= 0.6:
                danger_level = 'высокий'
            elif overall_violence_score >= 0.4:
                danger_level = 'средний'
            elif overall_violence_score >= 0.2:
                danger_level = 'низкий'
            else:
                danger_level = 'безопасно'
            
            # Сбор всех обнаруженных проблем
            detected_issues = []
            all_behaviors = set()
            
            for analysis in frame_analyses:
                behaviors = analysis.get('detected_behaviors', [])
                all_behaviors.update(behaviors)
                
                if analysis.get('is_violent', False):
                    detected_issues.append({
                        'timestamp': f"{int(analysis['timestamp']//60):02d}:{int(analysis['timestamp']%60):02d}",
                        'type': 'violence_detected',
                        'description': analysis.get('description', ''),
                        'severity': 'высокая' if analysis.get('violence_level', 0) >= 7 else 'средняя',
                        'behaviors': behaviors
                    })
            
            # Проблемные моменты с временными метками
            problematic_moments = [issue for issue in detected_issues if issue.get('severity') == 'высокая']
            
            result = {
                'video_path': video_path,
                'is_violent': is_violent,
                'violence_score': round(overall_violence_score, 3),
                'danger_level': danger_level,
                'event_type': sequence_analysis.get('event_type', 'unknown'),
                'escalation_detected': sequence_analysis.get('escalation_detected', False),
                'detected_issues': detected_issues,
                'detected_behaviors': list(all_behaviors),
                'problematic_moments': problematic_moments,
                'participant_analysis': sequence_analysis.get('participant_analysis', {}),
                'timeline_analysis': sequence_analysis.get('timeline_analysis', ''),
                'detailed_analysis': {
                    'frame_analyses': frame_analyses,
                    'sequence_analysis': sequence_analysis,
                    'frames_analyzed': len(frames_with_timestamps)
                },
                'video_info': {
                    'frames_analyzed': len(frames_with_timestamps),
                    'analysis_method': 'local_llm' if self.vision_model and self.text_model else 'fallback'
                },
                'timestamp': datetime.now().isoformat(),
                'analysis_version': '2.0_llm'
            }
            
            self.logger.info(f"Анализ видео завершен. Тип события: {sequence_analysis.get('event_type')}, "
                           f"Балл агрессивности: {overall_violence_score:.3f}, Опасно: {is_violent}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Ошибка при анализе видео: {e}")
            return {
                'error': f'Ошибка анализа видео: {str(e)}',
                'video_path': video_path,
                'timestamp': datetime.now().isoformat()
            }
    
    def batch_analyze(self, video_paths: List[str]) -> List[Dict[str, Any]]:
        """Пакетный анализ нескольких видео"""
        results = []
        
        for i, video_path in enumerate(video_paths):
            self.logger.info(f"Анализ видео {i+1}/{len(video_paths)}: {video_path}")
            result = self.analyze(video_path)
            results.append(result)
        
        return results
