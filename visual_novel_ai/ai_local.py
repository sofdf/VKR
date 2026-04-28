import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import logging
from typing import Dict
import gc

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LocalAIModel:
    """Локальная модель ИИ для генерации уникальных ответов"""

    def __init__(self):
        self.model_name = "microsoft/phi-1_5"  # Очень легкая модель, 1.3B параметров
        self.model = None
        self.tokenizer = None
        self.generator = None
        self.device = self._get_device()
        self._load_model()

    def _get_device(self):
        """Определение устройства"""
        if torch.cuda.is_available():
            return "cuda"
        elif torch.backends.mps.is_available():  # Для Mac
            return "mps"
        else:
            return "cpu"

    def _load_model(self):
        """Загрузка легкой локальной модели"""
        try:
            logger.info(f"Загрузка локальной модели {self.model_name} на {self.device}...")

            # Ускоренная загрузка
            import os
            os.environ["HF_HUB_ENABLE_HF_TRANSFER"] = "1"

            # Загружаем токенизатор и модель
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32 if self.device == "cpu" else torch.float16,
                trust_remote_code=True,
                device_map="auto" if self.device != "cpu" else None
            )

            if self.device == "cpu":
                self.model = self.model.to("cpu")

            self.model.eval()

            logger.info("Локальная модель успешно загружена!")

        except Exception as e:
            logger.error(f"Ошибка загрузки модели: {e}")
            self._load_ultra_light_model()

    def _load_ultra_light_model(self):
        """Загрузка самой легкой модели в случае ошибки"""
        try:
            logger.info("Попытка загрузки супер-легкой модели...")

            # GPT-2 small на русском
            self.model_name = "sberbank-ai/rugpt2_small"

            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                pad_token="[PAD]"
            )

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32
            ).to(self.device)

            self.model.eval()
            logger.info("Супер-легкая модель загружена!")

        except Exception as e:
            logger.error(f"Ошибка загрузки легкой модели: {e}")
            self.model = None

    def generate_response(self, context: Dict, character_traits: Dict, player_message: str) -> str:
        """Генерация уникального ответа"""
        if self.model is None or self.tokenizer is None:
            return "Извините, система временно недоступна. Обновите страницу."

        try:
            # Создаем уникальный промпт
            prompt = self._create_unique_prompt(context, character_traits, player_message)

            # Токенизация
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=512
            ).to(self.device)

            # Генерация
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=100,
                    temperature=0.8,
                    top_p=0.9,
                    repetition_penalty=1.2,
                    do_sample=True,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                    num_return_sequences=1
                )

            # Декодируем ответ
            full_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

            # Извлекаем только ответ персонажа
            response = self._extract_response(full_text, prompt, character_traits['name'])

            # Очистка памяти
            del inputs, outputs
            torch.cuda.empty_cache() if torch.cuda.is_available() else None
            gc.collect()

            return response if response else self._get_fallback_response(character_traits)

        except Exception as e:
            logger.error(f"Ошибка генерации: {e}")
            return self._get_fallback_response(character_traits)

    def _create_unique_prompt(self, context: Dict, character_traits: Dict, player_message: str) -> str:
        """Создание уникального промпта для каждого запроса"""

        # Форматируем историю
        history_text = ""
        if 'history' in context and context['history']:
            for entry in context['history'][-3:]:  # Последние 3 сообщения
                if entry['sender'] == 'player':
                    history_text += f"Человек: {entry['message']}\n"
                elif entry['sender'] == 'character':
                    history_text += f"ИИ: {entry['message']}\n"

        prompt = f"""Ты - {character_traits['name']}, {character_traits['personality']}.
Твоя манера речи: {character_traits['speech_style']}.
Твоя цель: {character_traits['goals']}.

Контекст: {context.get('story_context', '')}

Предыдущий диалог:
{history_text if history_text else 'Диалог начинается.'}

Человек: {player_message}
{character_traits['name']}:"""

        return prompt

    def _extract_response(self, full_text: str, prompt: str, character_name: str) -> str:
        """Извлекаем только ответ ИИ из сгенерированного текста"""
        # Удаляем промпт
        if prompt in full_text:
            response = full_text[len(prompt):].strip()
        else:
            response = full_text

        # Удаляем все, что после первого перехода на новую строку с "Человек:" или "ИИ:"
        for marker in ["\nЧеловек:", "\nИИ:", "\nЧеловек", "\nИИ", f"\n{character_name}:"]:
            if marker in response:
                response = response.split(marker)[0].strip()

        # Убираем повторения имени персонажа в начале
        if response.startswith(f"{character_name}:"):
            response = response[len(f"{character_name}:"):].strip()

        # Обрезаем до последнего законченного предложения
        for punct in ['.', '!', '?', '...']:
            if punct in response:
                last_punct = response.rfind(punct)
                if last_punct != -1:
                    response = response[:last_punct + 1]
                    break

        # Если ответ слишком длинный, обрезаем
        if len(response) > 300:
            sentences = response.split('. ')
            if len(sentences) > 2:
                response = '. '.join(sentences[:2]) + '.'

        return response if response else ""

    def _get_fallback_response(self, character_traits: Dict) -> str:
        """Уникальные fallback ответы"""
        import random
        fallbacks = [
            f"{character_traits['name']} задумчиво смотрит на вас, затем говорит: 'Интересный вопрос...'",
            f"{character_traits['name']} улыбается: 'Давайте поговорим о чем-то другом. Что вас интересует?'",
            f"{character_traits['name']} замирает на мгновение: 'Эта тема сложна для обсуждения. Спросите что-нибудь еще.'",
            f"{character_traits['name']} кивает: 'Я понимаю. Давайте продолжим наш диалог.'"
        ]
        return random.choice(fallbacks)