# config_ai.py
import torch


class AIConfig:
    """Конфигурация AI модели"""

    # Настройки модели
    MODEL_NAME = "unsloth/Llama-3.2-1B-Instruct"
    CACHE_DIR = "./models"

    # Параметры генерации
    MAX_INPUT_TOKENS = 384
    MAX_OUTPUT_TOKENS = 80
    TEMPERATURE = 0.85
    TOP_P = 0.92
    TOP_K = 50
    REPETITION_PENALTY = 1.3

    # Оптимизации для CPU
    TORCH_DTYPE = torch.float32
    USE_COMPILE = True  # Компиляция модели для ускорения

    # Настройки промпта
    SYSTEM_PROMPT_TEMPLATE = """Ты - {character_name}, персонаж визуальной новеллы.
Характер: {personality}
Речь: {speech_style}
Цель: {goals}

Контекст: {story_context}

Отвечай кратко (2-3 предложения), естественно и дружелюбно.
Задавай встречные вопросы. Будь любознательным."""

    @classmethod
    def get_device(cls):
        """Определяет устройство для вычислений"""
        if torch.cuda.is_available():
            return "cuda"
        elif torch.backends.mps.is_available():
            return "mps"
        else:
            return "cpu"