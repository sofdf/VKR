import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from config import Config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIModel:
    def __init__(self):
        self.config = Config()
        self.model = None
        self.tokenizer = None
        self.generator = None
        self._load_model()

    def _load_model(self):
        """Загрузка модели ИИ"""
        try:
            logger.info("Загрузка модели ИИ...")

            # Используем небольшую модель для локального запуска
            model_name = self.config.AI_MODEL_NAME

            self.tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                cache_dir=self.config.AI_MODEL_CACHE_DIR
            )

            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                cache_dir=self.config.AI_MODEL_CACHE_DIR,
                torch_dtype=torch.float32
            )

            # Создание пайплайна для генерации текста
            self.generator = pipeline(
                'text-generation',
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if torch.cuda.is_available() else -1
            )

            logger.info("Модель ИИ успешно загружена")

        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}")
            # Fallback на простую модель
            self._load_fallback_model()

    def _load_fallback_model(self):
        """Загрузка более простой модели в случае ошибки"""
        try:
            # Альтернативная модель, если основная не загрузилась
            fallback_model = "sberbank-ai/rugpt3small_based_on_gpt2"

            self.tokenizer = AutoTokenizer.from_pretrained(fallback_model)
            self.model = AutoModelForCausalLM.from_pretrained(fallback_model)

            self.generator = pipeline(
                'text-generation',
                model=self.model,
                tokenizer=self.tokenizer
            )

            logger.info("Загружена резервная модель ИИ")

        except Exception as e:
            logger.error(f"Ошибка загрузки резервной модели: {e}")
            self.generator = None

    def generate_response(self, context, character_traits, player_message):
        """Генерация ответа на основе контекста и сообщения игрока"""
        if self.generator is None:
            return "Извините, система ИИ временно недоступна. Попробуйте позже."

        try:
            # Формирование промпта для модели
            prompt = self._create_prompt(context, character_traits, player_message)

            # Генерация ответа
            generated = self.generator(
                prompt,
                max_length=self.config.MAX_INPUT_LENGTH + self.config.MAX_OUTPUT_LENGTH,
                temperature=self.config.TEMPERATURE,
                top_p=self.config.TOP_P,
                repetition_penalty=self.config.REPETITION_PENALTY,
                do_sample=True,
                num_return_sequences=1
            )

            # Извлечение сгенерированного текста
            response = generated[0]['generated_text']

            # Удаление промпта из ответа
            response = response[len(prompt):].strip()

            # Очистка ответа
            response = self._clean_response(response)

            return response

        except Exception as e:
            logger.error(f"Ошибка генерации: {e}")
            return f"{character_traits['name']} задумчиво смотрит на вас, но ничего не говорит."

    def _create_prompt(self, context, character_traits, player_message):
        """Создание промпта для модели"""
        prompt = f"""Контекст истории: {context}

Персонаж: {character_traits['name']}
Характер: {character_traits['personality']}
Особенности речи: {character_traits['speech_style']}
Цели: {character_traits['goals']}

История диалога:
{self._format_history(context.get('history', []))}

Игрок: {player_message}
{character_traits['name']}:"""

        return prompt

    def _format_history(self, history):
        """Форматирование истории диалога"""
        if not history:
            return "Диалог только начинается."

        formatted = []
        for i, entry in enumerate(history[-5:]):  # Последние 5 реплик
            sender = entry.get('sender', 'Неизвестно')
            message = entry.get('message', '')

            if sender == 'player':
                formatted.append(f"Игрок: {message}")
            elif sender == 'character':
                char_name = entry.get('character', 'Персонаж')
                formatted.append(f"{char_name}: {message}")

        return "\n".join(formatted)

    def _clean_response(self, text):
        """Очистка сгенерированного текста"""
        # Удаление лишних пробелов
        text = ' '.join(text.split())

        # Обрезка до первого знака препинания, если текст слишком длинный
        punctuation = ['.', '!', '?', '...']
        for punct in punctuation:
            if punct in text[100:]:  # После первых 100 символов
                idx = text.find(punct, 100)
                if idx != -1:
                    text = text[:idx + 1]
                    break

        return text