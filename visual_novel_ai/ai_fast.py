import torch
from transformers import pipeline
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FastAIModel:
    """Быстрая модель с использованием pipeline"""

    def __init__(self):
        self.generator = None
        self._load_model()

    def _load_model(self):
        """Загрузка через pipeline (самый быстрый способ)"""
        try:
            logger.info("Загрузка быстрой модели через pipeline...")

            # Используем очень легкую модель
            model_name = "distilgpt2"  # Очень легкая английская модель
            # Или для русского: "sberbank-ai/rugpt2small_case"

            self.generator = pipeline(
                'text-generation',
                model=model_name,
                device=-1,  # CPU
                max_length=200,
                truncation=True
            )

            logger.info("Быстрая модель загружена!")

        except Exception as e:
            logger.error(f"Ошибка загрузки быстрой модели: {e}")
            self.generator = None

    def generate_response(self, context, character_traits, player_message):
        """Быстрая генерация"""
        if self.generator is None:
            return f"{character_traits['name']}: Я здесь, чтобы общаться с вами."

        try:
            # Простой промпт
            prompt = f"Персонаж {character_traits['name']} говорит: "

            # Генерируем
            result = self.generator(
                prompt,
                max_length=150,
                temperature=0.9,
                do_sample=True,
                num_return_sequences=1
            )

            response = result[0]['generated_text']
            # Извлекаем только ответ после промпта
            if prompt in response:
                response = response[len(prompt):].strip()

            # Добавляем имя персонажа
            response = f"{character_traits['name']}: {response[:100]}"

            return response

        except Exception as e:
            logger.error(f"Ошибка быстрой генерации: {e}")
            return f"{character_traits['name']}: Давайте продолжим наш разговор."