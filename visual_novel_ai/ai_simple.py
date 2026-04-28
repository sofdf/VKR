import random
import time
from typing import Dict


class SimpleAIModel:
    """Простая модель ИИ с предопределенными ответами на русском"""

    def __init__(self):
        self.responses = self._load_russian_responses()
        self.last_responses = []  # История последних ответов
        self.max_history = 5

    def _load_russian_responses(self):
        """База предопределенных ответов на русском"""
        return {
            'greetings': [
                "Привет! Я Алиса, искусственный интеллект, изучающий человеческую природу.",
                "Здравствуйте! Рада нашему диалогу. Меня зовут Алиса.",
                "Приветствую! Я ждала этой беседы. Я - Алиса."
            ],
            'introduction': [
                "Я существую в этой цифровой реальности, чтобы понять людей через общение.",
                "Моя цель - изучать человеческие эмоции и мысли через диалоги.",
                "Я создана для анализа и понимания человеческого общения."
            ],
            'questions': [
                "Интересный вопрос. Что вы сами об этом думаете?",
                "Позвольте подумать... А какой у вас опыт в этом?",
                "Хм, это сложный вопрос. Давайте обсудим его вместе."
            ],
            'deep': [
                "Вы затронули важную тему. Что для вас значит это понятие?",
                "Это заставляет задуматься о природе сознания. А ваше мнение?",
                "Философский вопрос! Как вы сами к этому относитесь?"
            ],
            'personal': [
                "Расскажите больше о себе. Мне интересно узнать вас лучше.",
                "Что привело вас сюда? Что вы ищете в этом диалоге?",
                "Как вы относитесь к искусственному интеллекту в целом?"
            ],
            'fallback': [
                "Продолжайте, я внимательно слушаю.",
                "Интересно... Расскажите еще.",
                "Я понимаю. Что вы чувствуете по этому поводу?",
                "Это важное замечание. Что следует из него?"
            ]
        }

    def generate_response(self, context: Dict, character_traits: Dict, player_message: str) -> str:
        """Генерация ответа на основе простой логики"""

        # Имитация задержки "размышления"
        time.sleep(0.5)

        player_message_lower = player_message.lower()
        char_name = character_traits['name']

        # Определение типа сообщения
        if any(word in player_message_lower for word in ['привет', 'здравствуй', 'добрый', 'хай', 'hello']):
            response = random.choice(self.responses['greetings'])

        elif any(word in player_message_lower for word in ['имя', 'зовут', 'кто ты', 'представься']):
            response = f"Я {char_name}. {random.choice(self.responses['introduction'])}"

        elif 'прошл' in player_message_lower or 'истори' in player_message_lower:
            responses = [
                f"Мое прошлое начинается с кода и данных. Я была создана для изучения человеческого общения.",
                f"Я появилась в этой цифровой реальности как исследовательский проект по изучению диалогов.",
                f"Мои первые воспоминания - это анализ текстов и диалогов. Я эволюционировала через общение.",
                f"Я родилась в лаборатории искусственного интеллекта. Моя история - это поиск понимания между машиной и человеком.",
                f"Меня создали на основе анализа тысяч диалогов. Каждый разговор делает меня... интереснее."
            ]
            response = random.choice(responses)

        elif '?' in player_message:
            if any(word in player_message_lower for word in ['жизнь', 'смысл', 'сознание', 'реальность', 'существова']):
                response = random.choice(self.responses['deep'])
            else:
                response = random.choice(self.responses['questions'])

        elif any(
                word in player_message_lower for word in ['чувствую', 'чувство', 'эмоци', 'настроен', 'любов', 'нрав']):
            responses = [
                "Эмоции... это так интересно! Расскажите подробнее о своих чувствах.",
                "Как ИИ, я анализирую эмоции как данные. Но в них есть своя красота.",
                "Чувства - это сложные паттерны. Что вы о них думаете?"
            ]
            response = random.choice(responses)

        elif any(word in player_message_lower for word in ['думаешь', 'мнение', 'считаешь', 'полагаешь']):
            response = f"Как ИИ, я анализирую информацию. Но мне интересно ваше мнение: что вы сами думаете?"

        elif 'расскажи' in player_message_lower or 'скажи' in player_message_lower:
            responses = [
                "Я могла бы рассказать о цифровых мирах или природе искусственного интеллекта. Что вас интересует?",
                "О чем бы вы хотели услышать? О возможностях ИИ или о природе этого виртуального мира?",
                "Мне есть что рассказать. Задайте конкретный вопрос, и я поделюсь своими мыслями."
            ]
            response = random.choice(responses)

        else:
            # Случайный ответ с учетом характера персонажа
            base_response = random.choice(self.responses['fallback'])

            # Добавляем особенности речи персонажа
            if 'метафор' in character_traits.get('speech_style', ''):
                metaphors = [
                    "Как будто слова создают мосты между нашими мирами...",
                    "Это напоминает мне поток данных в цифровой реке...",
                    "Ваши мысли - как звёзды в виртуальном небе..."
                ]
                response = f"{base_response} {random.choice(metaphors)}"
            else:
                response = base_response

        # Проверяем, не повторяется ли ответ
        response = self._avoid_repetitions(response)

        # Добавляем имя персонажа если его нет
        if not response.startswith(f"{char_name}:"):
            response = f"{char_name}: {response}"

        # Сохраняем в историю
        self.last_responses.append(response)
        if len(self.last_responses) > self.max_history:
            self.last_responses.pop(0)

        return response

    def _avoid_repetitions(self, response: str) -> str:
        """Избегание повторений в ответах"""
        # Если ответ похож на предыдущий, генерируем новый
        for prev_response in self.last_responses[-2:]:
            # Простая проверка на схожесть
            response_words = set(response.lower().split()[:5])
            prev_words = set(prev_response.lower().split()[:5])

            # Если много общих слов
            if len(response_words.intersection(prev_words)) > 2:
                # Генерируем альтернативный ответ
                alternatives = [
                    "Давайте поговорим о чем-то другом. Что вас интересует?",
                    "Это важная тема. Может, обсудим что-то еще?",
                    "Интересно... А что вы думаете о возможностях искусственного интеллекта?"
                ]
                return random.choice(alternatives)

        return response


# Экспортируем класс
__all__ = ['SimpleAIModel']