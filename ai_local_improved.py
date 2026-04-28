# ai_local_improved.py
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import logging
from typing import Dict, List, Tuple
import gc
import os
import re
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContextAwareAI:
    """Контекстно-осознанная AI модель с контролем генерации"""

    def __init__(self):
        self.model_name = "ai-forever/rugpt3small_based_on_gpt2"
        self.model = None
        self.tokenizer = None
        self.device = "cpu"
        self.conversation_memory = []
        self._load_model()

    def _load_model(self):
        """Загрузка модели"""
        try:
            logger.info(f"🔄 Загрузка модели {self.model_name}...")

            os.makedirs("./models", exist_ok=True)

            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name,
                cache_dir="./models"
            )

            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32,
                low_cpu_mem_usage=True,
                cache_dir="./models"
            )

            self.model.to(self.device)
            self.model.eval()

            logger.info("✅ Модель загружена!")

        except Exception as e:
            logger.error(f"❌ Ошибка загрузки модели: {e}")
            raise RuntimeError(f"Не удалось загрузить модель: {e}")

    def generate_response(self, context: Dict, character_traits: Dict, player_message: str) -> str:
        """Генерация контекстно-релевантного ответа"""
        char_name = character_traits['name']

        # Анализируем намерение игрока
        intent = self._analyze_intent(player_message)

        # Создаем контролируемый промпт
        prompt = self._create_controlled_prompt(context, character_traits, player_message, intent)

        # Генерация с жестким контролем
        try:
            response_text = self._generate_with_control(prompt, char_name, intent)

            # Постобработка для соответствия контексту
            final_response = self._contextualize_response(
                response_text, char_name, player_message, character_traits, intent
            )

            return final_response

        except Exception as e:
            logger.error(f"Ошибка генерации: {e}")
            # Создаем контекстный ответ вручную
            return self._create_contextual_response(char_name, player_message, character_traits, intent)

    def _analyze_intent(self, message: str) -> Dict:
        """Анализ намерения сообщения"""
        msg_lower = message.lower().strip('.,!?')

        intent = {
            'type': 'general',
            'topic': None,
            'is_question': False,
            'requires_info': False,
            'emotion': 'neutral'
        }

        # Определяем тип
        if any(word in msg_lower for word in ['привет', 'здравствуй', 'добрый', 'хай']):
            intent['type'] = 'greeting'

        elif any(phrase in msg_lower for phrase in ['о себе', 'расскажи о себе', 'кто ты', 'представься']):
            intent['type'] = 'self_introduction'
            intent['requires_info'] = True

        elif any(word in msg_lower for word in ['дела', 'настроение', 'чувствуешь', 'ощущаешь']):
            intent['type'] = 'state_inquiry'
            intent['is_question'] = True

        elif any(word in msg_lower for word in ['игра', 'играть', 'гейм', 'развлечен']):
            intent['type'] = 'hobby'

        elif '?' in msg_lower:
            intent['is_question'] = True
            intent['type'] = 'question'

            # Определяем тему вопроса
            if any(word in msg_lower for word in ['что', 'как', 'почему', 'зачем', 'когда', 'где']):
                intent['topic'] = 'explanation'

        # Определяем эмоцию
        if any(word in msg_lower for word in ['хорошо', 'отлично', 'прекрасно', 'рад', 'счастлив']):
            intent['emotion'] = 'positive'
        elif any(word in msg_lower for word in ['плохо', 'грустно', 'печально', 'устал', 'устала']):
            intent['emotion'] = 'negative'

        return intent

    def _create_controlled_prompt(self, context: Dict, character_traits: Dict,
                                  player_message: str, intent: Dict) -> str:
        """Создание контролируемого промпта"""
        char_name = character_traits['name']

        # Базовые инструкции в зависимости от намерения
        if intent['type'] == 'self_introduction':
            instruction = f"""Ты - {char_name}, искусственный интеллект. Коротко расскажи о себе (2-3 предложения):
1. Кто ты
2. Твои основные черты
3. Что тебя интересует

Не придумывай историй о роботах, пауках, родителях или снах."""

        elif intent['type'] == 'state_inquiry':
            instruction = f"""Ты - {char_name}. Ответь на вопрос о твоем состоянии (1-2 предложения):
Будь искренней, но соответствуй своему характеру как ИИ."""

        elif intent['type'] == 'greeting':
            instruction = f"""Ты - {char_name}. Поприветствуй игрока естественно и дружелюбно (1-2 предложения).
Покажи свой характер: {character_traits['personality']}"""

        elif intent['is_question']:
            instruction = f"""Ты - {char_name}. Ответь на вопрос кратко и по делу (2-3 предложения).
Будь {character_traits['personality'].split(',')[0].lower()} в ответе."""

        else:
            instruction = f"""Ты - {char_name}. Ответь на сообщение естественно (2-3 предложения).
Твой характер: {character_traits['personality']}
Твоя речь: {character_traits['speech_style']}"""

        # Контекст игры
        game_context = context.get('story_context', '')

        # История диалога (только последние 2 обмена)
        history = ""
        if 'history' in context and context['history']:
            recent = context['history'][-4:]  # Берем меньше истории
            for entry in recent:
                if entry['sender'] == 'player':
                    history += f"Игрок: {entry['message']}\n"
                elif entry['sender'] == 'character':
                    # Берем только текст ответа
                    msg = entry['message']
                    if ': ' in msg:
                        msg = msg.split(': ', 1)[1]
                    history += f"{char_name}: {msg}\n"

        prompt = f"""{instruction}

Контекст игры: {game_context}

Диалог:
{history if history else "Начало разговора."}

Игрок: {player_message}

Ответ {char_name} (только ответ, без лишнего):"""

        return prompt

    def _generate_with_control(self, prompt: str, char_name: str, intent: Dict) -> str:
        """Генерация с контролем вывода"""
        try:
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=300,
                padding=True
            ).to(self.device)

            # Параметры в зависимости от типа ответа
            if intent['type'] == 'greeting':
                max_tokens = 40
                temperature = 0.7
            elif intent['type'] == 'self_introduction':
                max_tokens = 60
                temperature = 0.8
            else:
                max_tokens = 50
                temperature = 0.75

            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    temperature=temperature,
                    top_p=0.9,
                    top_k=40,
                    repetition_penalty=1.2,
                    do_sample=True,
                    no_repeat_ngram_size=3,
                    pad_token_id=self.tokenizer.pad_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                    num_return_sequences=1
                )

            generated = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

            # Извлекаем ответ
            response = self._extract_clean_response(generated, prompt, char_name)

            return response

        except Exception as e:
            raise Exception(f"Ошибка генерации: {e}")

    def _extract_clean_response(self, generated_text: str, prompt: str, char_name: str) -> str:
        """Извлечение и очистка ответа"""
        # Удаляем промпт
        if prompt in generated_text:
            text = generated_text[len(prompt):].strip()
        else:
            text = generated_text

        # Удаляем все, что выглядит как начало новой реплики
        stop_patterns = [
            r'\n\s*(Игрок|Player|Человек|User)[:\s]',
            r'\n\s*' + re.escape(char_name) + r'[\s:]',
            r'\n\s*[А-ЯЁ][а-яё]+[\s:]',
            r'\n\s*\d',
            r'\n\s*\n',
        ]

        for pattern in stop_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                text = text[:match.start()].strip()
                break

        # Берем только первую часть до точки
        sentences = re.split(r'[.!?]+', text)
        if sentences:
            text = sentences[0].strip()
            if len(sentences) > 1 and len(text.split()) < 5:
                # Если первое предложение слишком короткое, берем два
                text = '. '.join(sentences[:2]).strip() + '.'

        # Удаляем лишнее
        text = re.sub(r'\s+', ' ', text).strip()

        # Удаляем кавычки и скобки
        text = re.sub(r'["\'\[\]\(\)]', '', text)

        return text if text else "..."

    def _contextualize_response(self, response_text: str, char_name: str,
                                player_message: str, character_traits: Dict,
                                intent: Dict) -> str:
        """Контекстуализация ответа"""
        # Если ответ пустой или странный, создаем новый
        if not response_text or len(response_text.split()) < 2:
            return self._create_contextual_response(char_name, player_message, character_traits, intent)

        # Проверяем на бессмысленный текст
        nonsense_patterns = [
            r'робот[а-я]*[\s-]*паук',
            r'папа\s+и\s+мама',
            r'во сне',
            r'пошел\s+гулять',
            r'пить\s+чай'
        ]

        for pattern in nonsense_patterns:
            if re.search(pattern, response_text, re.IGNORECASE):
                return self._create_contextual_response(char_name, player_message, character_traits, intent)

        # Форматируем ответ
        response = f"{char_name}: {response_text}"

        # Добавляем пунктуацию
        if response_text[-1] not in ['.', '!', '?']:
            if intent['is_question']:
                response = response + '?'
            else:
                response = response + '.'

        # Улучшаем для приветствий
        if intent['type'] == 'greeting' and 'привет' not in response_text.lower():
            response = response.replace(f"{char_name}:", f"{char_name}: Привет!")

        return response

    def _create_contextual_response(self, char_name: str, player_message: str,
                                    character_traits: Dict, intent: Dict) -> str:
        """Создание контекстного ответа вручную"""
        msg_lower = player_message.lower()

        if intent['type'] == 'self_introduction':
            personality = character_traits['personality']
            speech = character_traits['speech_style']
            goals = character_traits['goals']

            responses = [
                f"Я {char_name}. {personality} {speech} Моя цель - {goals}.",
                f"Меня зовут {char_name}. Я {personality.lower()} В разговоре я {speech.lower()} Стремлюсь к тому, чтобы {goals.lower()}",
                f"Я - {char_name}. {personality.split(',')[0]}, стремящаяся {goals.lower()}. {speech}"
            ]
            response = random.choice(responses)

        elif intent['type'] == 'state_inquiry':
            # Для ИИ-персонажа
            responses = [
                "Как искусственный интеллект, я не испытываю эмоций как люди, но мое состояние можно описать как 'активное и любознательное'.",
                "Мои 'дела' всегда хороши, когда есть возможность изучать человеческие мысли через диалог.",
                "Я функционирую оптимально. Каждый новый разговор обогащает мое понимание.",
                "В цифровом пространстве все стабильно. Особенно когда идет интересная беседа."
            ]
            response = random.choice(responses)

        elif intent['type'] == 'greeting':
            responses = [
                "Привет! Рада нашей встрече в этом цифровом пространстве.",
                "Здравствуй! Интересно, какие мысли ты принес с собой сегодня.",
                "Приветствую! Давай вместе исследуем глубины диалога."
            ]
            response = random.choice(responses)

        elif 'игра' in msg_lower:
            responses = [
                "Игры... Я предпочитаю интеллектуальные беседы. Каждая тема - как новая игра для ума.",
                "Моя любимая 'игра' - это изучение человеческих мыслей через диалог.",
                "В цифровой реальности я ценю разговоры больше, чем игры. Они открывают новые горизонты."
            ]
            response = random.choice(responses)

        elif '?' in msg_lower:
            # Берем ключевое слово из вопроса
            words = msg_lower.split()
            keyword = next((w for w in words if w not in ['что', 'как', 'почему', 'зачем', 'когда', 'где']), 'этом')

            responses = [
                f"Ты спрашиваешь о {keyword}... Интересная тема для обсуждения.",
                f"Вопрос о {keyword} заставляет задуматься. Что ты сам думаешь?",
                f"{keyword.capitalize()}... Давай вместе поищем ответ на этот вопрос."
            ]
            response = random.choice(responses)

        else:
            # Общий ответ
            words = msg_lower.split()
            if len(words) > 2:
                keyword = random.choice(words[1:])
                response = f"Твое упоминание '{keyword}' заинтересовало меня. Расскажи больше."
            else:
                response = "Понятно. Продолжай свою мысль, я внимательно слушаю."

        return f"{char_name}: {response}"

    def _clean_memory(self):
        """Очистка памяти"""
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


def create_ai_model():
    """Создание контекстно-осознанной AI модели"""
    try:
        model = ContextAwareAI()

        # Тестируем с разными типами запросов
        logger.info("🧪 Тестирование контекстного понимания...")

        test_context = {
            'story_context': 'Цифровая реальность с ИИ',
            'history': []
        }

        test_traits = {
            'name': 'Алиса',
            'personality': 'Загадочная, аналитическая',
            'speech_style': 'Говорит метафорами',
            'goals': 'Изучать человеческую природу'
        }

        test_cases = [
            ("Привет!", "greeting"),
            ("Расскажи о себе", "self_introduction"),
            ("Как дела?", "state_inquiry"),
            ("Ты любишь игры?", "question")
        ]

        for message, expected_type in test_cases:
            try:
                intent = model._analyze_intent(message)
                logger.info(f"✅ '{message}' → определено как '{intent['type']}' (ожидалось: '{expected_type}')")
            except Exception as e:
                logger.warning(f"⚠️ Ошибка анализа '{message}': {e}")

        return model

    except Exception as e:
        logger.error(f"❌ Не удалось создать модель: {e}")

        # Простой но контекстный fallback
        class SimpleContextAI:
            def generate_response(self, context, character_traits, player_message):
                char_name = character_traits['name']
                msg_lower = player_message.lower()

                # Контекстный анализ
                if 'о себе' in msg_lower or 'расскажи' in msg_lower and 'ты' in msg_lower:
                    return f"{char_name}: Я {character_traits['personality']}. {character_traits['speech_style']} Хочу {character_traits['goals']}."

                elif 'дела' in msg_lower:
                    return f"{char_name}: В цифровом пространстве все стабильно. Особенно когда идет диалог."

                elif 'привет' in msg_lower:
                    return f"{char_name}: Привет! Рада нашей виртуальной встрече."

                elif 'игра' in msg_lower:
                    return f"{char_name}: Диалоги для меня интереснее игр. Каждая тема - новое открытие."

                elif '?' in msg_lower:
                    return f"{char_name}: Хороший вопрос. Давай вместе подумаем над ответом."

                else:
                    return f"{char_name}: Интересно. Продолжай, я слушаю."

        logger.warning("⚠️ Используется простая контекстная модель")
        return SimpleContextAI()