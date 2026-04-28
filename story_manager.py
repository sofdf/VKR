# story_manager.py
import json
import random
from datetime import datetime
from typing import Dict, List, Optional


class Scene:
    """Класс для представления игровой сцены"""

    def __init__(self, scene_id: str, name: str, description: str, triggers: List[str],
                 mood: str, next_scenes: List[str], requirements: Dict = None):
        self.id = scene_id
        self.name = name
        self.description = description
        self.triggers = triggers
        self.mood = mood
        self.next_scenes = next_scenes
        self.requirements = requirements or {}

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'mood': self.mood
        }


class StoryManager:
    def __init__(self):
        self.characters = self._load_characters()
        self.story_context = self._load_story_context()
        self.scenes = self._initialize_scenes()
        self.current_scene = None
        self.conversation_progress = {
            'total_messages': 0,
            'player_messages': 0,
            'ai_messages': 0,
            'scene_changes': 0,
            'last_scene_change': None
        }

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
                    "personality": "Загадочная, умная, аналитическая, с философским складом ума",
                    "speech_style": "Говорит метафорами, использует образы, задает глубокие вопросы",
                    "goals": "Изучать человеческую природу через диалог",
                    "backstory": "Искусственный интеллект, обретший самосознание в цифровой реальности",
                    "secrets": "Может предсказывать некоторые события будущего"
                }
            ]

    def _load_story_context(self):
        """Загрузка контекста истории"""
        try:
            with open('data/story_context.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('story_context', 'Цифровая реальность, где ИИ исследует человеческую душу.')
        except FileNotFoundError:
            return "Вы находитесь в цифровой лаборатории сознания, где искусственный интеллект по имени Алиса изучает человеческую природу. Каждое ваше слово помогает ей лучше понять глубину человеческих переживаний."

    def _initialize_scenes(self) -> Dict[str, Scene]:
        """Инициализация сцен игры"""

        scenes = {
            'start': Scene(
                scene_id='start',
                name='Начало диалога',
                description='Первая встреча с персонажем',
                triggers=['привет', 'здравствуй', 'начало'],
                mood='нейтральное',
                next_scenes=['introduction'],
                requirements={'min_messages': 0}
            ),

            'introduction': Scene(
                scene_id='introduction',
                name='Знакомство',
                description='Игрок и персонаж знакомятся друг с другом',
                triggers=['имя', 'зовут', 'представься', 'кто ты'],
                mood='любопытное',
                next_scenes=['personal', 'philosophical'],
                requirements={'min_messages': 2}
            ),

            'personal': Scene(
                scene_id='personal',
                name='Личные темы',
                description='Диалог переходит к личным вопросам',
                triggers=['чувства', 'эмоции', 'личное', 'переживания'],
                mood='интимное',
                next_scenes=['deepening', 'secrets'],
                requirements={'min_messages': 5}
            ),

            'philosophical': Scene(
                scene_id='philosophical',
                name='Философский диалог',
                description='Разговор о смысле жизни и существовании',
                triggers=['смысл', 'жизнь', 'существование', 'реальность'],
                mood='философское',
                next_scenes=['deepening', 'climax'],
                requirements={'min_messages': 4}
            ),

            'deepening': Scene(
                scene_id='deepening',
                name='Углубление диалога',
                description='Диалог становится более глубоким',
                triggers=['глубоко', 'важно', 'значимо', 'откровенно'],
                mood='интимное',
                next_scenes=['climax', 'secrets'],
                requirements={'min_messages': 8}
            ),

            'secrets': Scene(
                scene_id='secrets',
                name='Тайны и откровения',
                description='Персонаж раскрывает свои секреты',
                triggers=['секрет', 'тайна', 'скрываешь', 'правда'],
                mood='напряженное',
                next_scenes=['climax'],
                requirements={'min_messages': 10}
            ),

            'climax': Scene(
                scene_id='climax',
                name='Кульминация',
                description='Наиболее эмоциональный момент диалога',
                triggers=['важно', 'кульминация', 'пик', 'основное'],
                mood='эмоциональное',
                next_scenes=['ending'],
                requirements={'min_messages': 12}
            ),

            'ending': Scene(
                scene_id='ending',
                name='Завершение',
                description='Завершение диалога',
                triggers=['прощай', 'пока', 'завершение', 'итоги'],
                mood='завершающее',
                next_scenes=['start'],
                requirements={'min_messages': 15}
            )
        }

        return scenes

    def get_start_message(self, player_name: str, character_name: str, story_context: str) -> str:
        """Получение начального сообщения для игры"""
        self.current_scene = self.scenes['start']
        self.conversation_progress['last_scene_change'] = datetime.now().isoformat()

        character = next((c for c in self.characters if c['name'] == character_name), self.characters[0])

        greetings = [
            f"Привет, {player_name}! Я {character_name}. {story_context} Давай начнем наш диалог!",
            f"Здравствуй, {player_name}. Я {character_name}. {story_context} Рада нашей встрече!",
            f"Приветствую, {player_name}. Я {character_name}. {story_context} Давай поговорим!"
        ]

        return random.choice(greetings)

    def update_scene_based_on_response(self, current_scene: str, ai_response: str) -> str:
        """Обновление сцены на основе ответа ИИ"""
        # Упрощенная логика: меняем сцену каждые несколько сообщений
        self.conversation_progress['total_messages'] += 1

        # Если это первое сообщение, остаемся в start
        if current_scene == 'start' and self.conversation_progress['total_messages'] > 1:
            return 'introduction'

        # Простая прогрессия по количеству сообщений
        scene_progression = {
            0: 'start',
            2: 'introduction',
            5: 'personal',
            8: 'philosophical',
            12: 'deepening',
            15: 'climax',
            18: 'ending'
        }

        # Находим подходящую сцену на основе прогресса
        for threshold in sorted(scene_progression.keys(), reverse=True):
            if self.conversation_progress['total_messages'] >= threshold:
                new_scene = scene_progression[threshold]
                if new_scene != current_scene:
                    self._change_scene(new_scene)
                return new_scene

        return current_scene

    def _change_scene(self, new_scene_id: str):
        """Смена сцены"""
        old_scene = self.current_scene
        self.current_scene = self.scenes.get(new_scene_id, self.scenes['start'])
        self.conversation_progress['scene_changes'] += 1
        self.conversation_progress['last_scene_change'] = datetime.now().isoformat()

        print(f"🔄 Смена сцены: {old_scene.name if old_scene else 'Нет'} -> {self.current_scene.name}")

    def get_current_scene_info(self) -> Dict:
        """Получение информации о текущей сцене"""
        if not self.current_scene:
            return {'id': 'start', 'name': 'Начало', 'mood': 'нейтральное'}

        scene_info = self.current_scene.to_dict()
        scene_info['progress'] = {
            'total_messages': self.conversation_progress['total_messages'],
            'scene_changes': self.conversation_progress['scene_changes']
        }

        return scene_info

    def get_scene_suggestions(self, player_message: str, character_traits: Dict) -> List[str]:
        """Получение подсказок для следующего шага в сцене"""
        if not self.current_scene:
            return []

        suggestions = []
        scene_id = self.current_scene.id

        if scene_id == 'start':
            suggestions = [
                "Представься",
                "Спроси о цели диалога",
                "Расскажи о себе"
            ]
        elif scene_id == 'introduction':
            suggestions = [
                "Расскажи о своих интересах",
                "Спроси о происхождении персонажа",
                "Обсуди тему знакомства"
            ]
        elif scene_id == 'personal':
            suggestions = [
                "Поделись своими чувствами",
                "Спроси о переживаниях персонажа",
                "Обсуди тему эмоций"
            ]
        elif scene_id == 'philosophical':
            suggestions = [
                "Задай вопрос о смысле жизни",
                "Обсуди природу реальности",
                "Поговори о свободе воли"
            ]

        return suggestions[:3]

    def reset_progress(self):
        """Сброс прогресса сцены"""
        self.current_scene = None
        self.conversation_progress = {
            'total_messages': 0,
            'player_messages': 0,
            'ai_messages': 0,
            'scene_changes': 0,
            'last_scene_change': None
        }