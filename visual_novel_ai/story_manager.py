import json
import random
from datetime import datetime


class StoryManager:
    def __init__(self):
        self.characters = self._load_characters()
        self.story_context = self._load_story_context()

    def _load_characters(self):
        """Загрузка персонажей"""
        try:
            with open('data/characters.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('characters', [])
        except FileNotFoundError:
            return [
                {
                    "id": 1,
                    "name": "Алиса",
                    "personality": "Любознательная, аналитическая, с чувством юмора",
                    "speech_style": "Говорит на литературном русском, использует метафоры",
                    "goals": "Понять человеческую природу через диалог"
                }
            ]

    def _load_story_context(self):
        """Загрузка контекста истории"""
        try:
            with open('data/story_context.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('story_context', 'Цифровая реальность, где ИИ изучает человечество.')
        except FileNotFoundError:
            return "Вы находитесь в цифровой реальности, созданной искусственным интеллектом для изучения человеческой природы."

    def get_start_message(self, player_name, character_name, story_context):
        """Получение начального сообщения для игры"""
        start_messages = [
            f"Добро пожаловать в мир нашей истории, {player_name}!",
            f"Сегодня вы встретитесь с {character_name}. {story_context}",
            f"Ваш выбор слов будет влиять на развитие сюжета. Будьте внимательны!",
            f"История начинается сейчас..."
        ]

        return " ".join(start_messages)

    def update_scene_based_on_response(self, current_scene, ai_response):
        """Обновление сцены на основе ответа ИИ"""
        scenes = ['start', 'introduction', 'deepening', 'philosophical', 'personal', 'climax', 'ending']

        # Простая логика: переходим к следующей сцене через каждые 3-5 сообщений
        try:
            current_index = scenes.index(current_scene)
            if current_index < len(scenes) - 1:
                return scenes[current_index + 1]
        except ValueError:
            pass

        return current_scene