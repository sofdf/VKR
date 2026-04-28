import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
import logging
from typing import Dict
import re
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SaigaAI:
    """Saiga 2 модель для качественных русских диалогов"""

    def __init__(self):
        self.model_name = "IlyaGusev/saiga2_7b_lora"
        self.model = None
        self.tokenizer = None
        self.device = self._get_device()
        self._load_model()

        # Шаблоны для Saiga
        self.system_template = """Ты - {character_name}, {personality}
Твоя цель: {goals}
Твой стиль речи: {speech_style}

Контекст: {story_context}

Ты ведешь естественный, дружелюбный диалог. Отвечай кратко и по делу."""

    def _get_device(self):
        """Определение устройства"""
        if torch.cuda.is_available():
            return "cuda"
        elif torch.backends.mps.is_available():
            return "mps"
        else:
            return "cpu"

    def _load_model(self):
        """Загрузка модели Saiga 2"""
        try:
            logger.info(f"🔄 Загрузка модели {self.model_name}...")

            # Загружаем токенизатор
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                trust_remote_code=True
            )

            # Настраиваем специальные токены
            self.tokenizer.pad_token = self.tokenizer.eos_token
            self.tokenizer.padding_side = "left"

            # Для CPU используем float32
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32,
                device_map=None,
                trust_remote_code=True
            )
            self.model = self.model.to(self.device)

            self.model.eval()
            logger.info("✅ Модель Saiga 2 успешно загружена!")

        except Exception as e:
            logger.error(f"❌ Ошибка загрузки Saiga: {e}")
            self._load_fallback_model()

    def _load_fallback_model(self):
        """Загрузка fallback модели"""
        try:
            logger.info("Загрузка fallback модели...")
            self.model_name = "sberbank-ai/rugpt3small_based_on_gpt2"

            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.tokenizer.pad_token = self.tokenizer.eos_token

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32
            ).to(self.device)

            self.model.eval()
            logger.info("✅ Fallback модель загружена")

        except Exception as e:
            logger.error(f"❌ Ошибка загрузки fallback: {e}")
            self.model = None

    def generate_response(self, context: Dict, character_traits: Dict, player_message: str) -> str:
        """Генерация ответа с помощью Saiga"""
        if self.model is None or self.tokenizer is None:
            return self._get_intelligent_fallback(character_traits, player_message)

        try:
            char_name = character_traits['name']

            # Создаем промпт для Saiga
            prompt = self._create_saiga_prompt(context, character_traits, player_message)

            # Токенизация
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True
            ).to(self.device)

            # Генерация
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=150,
                    temperature=0.7,
                    top_p=0.9,
                    repetition_penalty=1.15,
                    do_sample=True,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id
                )

            # Декодирование
            full_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

            # Извлечение и очистка ответа
            response = self._extract_saiga_response(full_text, prompt, char_name)

            return response

        except Exception as e:
            logger.error(f"Ошибка генерации: {e}")
            return self._get_intelligent_fallback(character_traits, player_message)

    def _create_saiga_prompt(self, context: Dict, character_traits: Dict, player_message: str) -> str:
        """Создание промпта в формате для Saiga"""
        char_name = character_traits['name']

        # Системный промпт
        system_prompt = self.system_template.format(
            character_name=char_name,
            personality=character_traits['personality'],
            goals=character_traits['goals'],
            speech_style=character_traits['speech_style'],
            story_context=context.get('story_context', 'Ты ведешь диалог с человеком.')
        )

        # Форматируем в стиле Saiga
        prompt = f"""system: {system_prompt}

human: {player_message}
bot: {char_name}:"""

        return prompt

    def _extract_saiga_response(self, full_text: str, prompt: str, char_name: str) -> str:
        """Извлечение ответа из текста Saiga"""
        # Удаляем промпт
        if prompt in full_text:
            response = full_text[len(prompt):].strip()
        else:
            response = full_text

        # Берем только первый ответ
        if "\nhuman:" in response:
            response = response.split("\nhuman:")[0].strip()

        # Удаляем лишние пробелы
        response = re.sub(r'\s+', ' ', response).strip()

        # Обрезаем до 200 символов
        if len(response) > 200:
            response = response[:200].rsplit(' ', 1)[0] + "..."

        # Добавляем имя персонажа
        if not response.startswith(f"{char_name}:"):
            response = f"{char_name}: {response}"

        return response

    def _get_intelligent_fallback(self, character_traits: Dict, player_message: str) -> str:
        """Умный fallback"""
        char_name = character_traits['name']
        msg_lower = player_message.lower()

        if any(word in msg_lower for word in ['расскажи', 'о себе', 'себе']):
            responses = [
                f"{char_name}: Я {char_name} - искусственный интеллект, созданный для изучения человеческого общения.",
                f"{char_name}: Привет! Я {char_name}, виртуальный собеседник. Моя цель - понимать, как люди мыслят и общаются.",
                f"{char_name}: Меня зовут {char_name}. Я существую в цифровом пространстве, чтобы изучать человеческую природу через диалоги."
            ]
        elif '?' in msg_lower:
            responses = [
                f"{char_name}: Хороший вопрос! Что ты сам думаешь об этом?",
                f"{char_name}: Интересно... Давай обсудим эту тему подробнее.",
                f"{char_name}: Над этим стоит подумать. Расскажи свое мнение!"
            ]
        else:
            responses = [
                f"{char_name}: Поняла тебя! Продолжай, мне интересно слушать.",
                f"{char_name}: Спасибо, что делишься этим. Что еще тебя волнует?",
                f"{char_name}: Интересно! Расскажи мне больше."
            ]

        return random.choice(responses)