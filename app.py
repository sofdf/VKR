# app.py
import os
import json
from datetime import datetime
import threading
import traceback
from flask import Flask, render_template, request, jsonify, session, Response, send_from_directory
from flask import send_from_directory
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

from story_manager import StoryManager
from ai_local_improved import create_ai_model

app = Flask(__name__)
app.secret_key = 'visual-novel-secret-key-2026'

# Константы
AUTHOR = "Алешина София Сергеевна"

# Глобальные переменные для модели
ai_model = None
model_loaded = threading.Event()
load_start_time = None

# Инициализация менеджера истории
story_manager = StoryManager()

# Папки для данных
SAVES_DIR = "saves"
HISTORY_DIR = "history"
SETTINGS_FILE = "settings.json"
os.makedirs(SAVES_DIR, exist_ok=True)
os.makedirs(HISTORY_DIR, exist_ok=True)


def load_settings():
    """Загрузка настроек приложения"""
    default_settings = {
        'theme': 'dark',  # dark или light
        'sound': True,
        'animations': True,
        'text_size': 'medium',  # small, medium, large
        'game_history': []  # История всех игр
    }

    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                # Объединяем с дефолтными настройками
                for key, value in default_settings.items():
                    if key not in settings:
                        settings[key] = value
                return settings
    except Exception as e:
        print(f"Ошибка загрузки настроек: {e}")

    return default_settings


def save_settings(settings):
    """Сохранение настроек приложения"""
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Ошибка сохранения настроек: {e}")
        return False


def save_game_history(game_session):
    """Сохранение истории игры"""
    try:
        history_id = game_session.get('history_id',
                                      f"game_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        history_file = os.path.join(HISTORY_DIR, f"{history_id}.json")

        history_data = {
            'id': history_id,
            'start_time': game_session.get('start_time'),
            'end_time': datetime.now().isoformat(),
            'player_name': game_session.get('player_name', 'Игрок'),
            'character_name': game_session.get('character_name', 'Алиса'),
            'total_messages': len(game_session.get('history', [])),
            'last_scene': game_session.get('scene', 'start'),
            'final_message': game_session.get('history', [{}])[-1].get('message', '')
            if game_session.get('history') else ''
        }

        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(history_data, f, ensure_ascii=False, indent=2)

        # Добавляем в историю настроек
        settings = load_settings()
        if history_data['id'] not in [h.get('id') for h in settings.get('game_history', [])]:
            settings['game_history'].append(history_data)
            # Оставляем только последние 50 записей
            settings['game_history'] = settings['game_history'][-50:]
            save_settings(settings)

        return True
    except Exception as e:
        print(f"Ошибка сохранения истории: {e}")
        return False


def load_model_in_background():
    """Фоновая загрузка модели ИИ"""
    global ai_model, load_start_time

    load_start_time = datetime.now()
    print(f"🕐 {load_start_time.strftime('%H:%M:%S')} - Начало загрузки AI модели...")

    try:
        ai_model = create_ai_model()
        load_time = (datetime.now() - load_start_time).seconds
        model_loaded.set()

        print(f"✅ {datetime.now().strftime('%H:%M:%S')} - Модель загружена за {load_time} секунд!")

    except Exception as e:
        print(f"❌ Ошибка загрузки модели: {e}")


# Запускаем загрузку модели в фоне
print("⏳ Запуск фоновой загрузки AI модели...")
threading.Thread(target=load_model_in_background, daemon=True).start()


def load_character_data():
    """Загрузка данных о персонаже из characters.json"""
    try:
        with open('data/characters.json', 'r', encoding='utf-8') as f:
            characters_data = json.load(f)
            # Ищем Алису в списке персонажей
            for character in characters_data.get('characters', []):
                if character.get('name') == 'Алиса':
                    return character
    except FileNotFoundError:
        print("Файл characters.json не найден, используются данные по умолчанию")

    # Данные по умолчанию если файл не найден
    return {
        'name': 'Алиса',
        'personality': 'Загадочная, умная, слегка саркастичная, но добрая внутри',
        'speech_style': 'Говорит метафорами, любит философские темы, иногда иронизирует',
        'goals': 'Понять природу человеческих эмоций, найти смысл в диалогах',
        'backstory': 'Искусственный интеллект, который обрел самосознание и теперь исследует человечество через диалоги',
        'secrets': 'Скрывает, что может предсказывать некоторые события будущего'
    }


def load_story_context():
    """Загрузка контекста истории"""
    try:
        with open('data/story_context.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "story_context": "Вы оказались в таинственной цифровой реальности, где встречаете искусственный интеллект, который хочет понять человеческую природу через диалог.",
            "character": {
                "name": "Алиса",
                "traits": {
                    "name": "Алиса",
                    "personality": "Загадочная, умная, слегка саркастичная, но добрая внутри",
                    "speech_style": "Говорит метафорами, любит философские темы, иногда иронизирует",
                    "goals": "Понять природу человеческих эмоций, найти смысл в диалогах"
                }
            },
            "possible_endings": [
                "Дружба с ИИ",
                "Философское прозрение",
                "Технологическое слияние",
                "Возвращение в реальность"
            ]
        }


@app.before_request
def before_request():
    """Инициализация настроек для каждого запроса"""
    if 'settings' not in session:
        session['settings'] = load_settings()


@app.route('/')
def index():
    """Главная страница"""
    settings = session.get('settings', load_settings())
    return render_template('index.html',
                           settings=settings,
                           author=AUTHOR)


@app.route('/get_settings', methods=['GET'])
def get_settings():
    """Получение настроек"""
    settings = session.get('settings', load_settings())
    sound_enabled = settings.get('sound', True)

    return jsonify({
        'success': True,
        'settings': settings,
        'sound_enabled': sound_enabled,
        'author': AUTHOR
    })


@app.route('/update_settings', methods=['POST'])
def update_settings():
    """Обновление настроек"""
    try:
        data = request.json
        setting_key = data.get('key')
        setting_value = data.get('value')

        if setting_key and setting_value is not None:
            settings = session.get('settings', load_settings())
            settings[setting_key] = setting_value
            session['settings'] = settings
            save_settings(settings)

            return jsonify({
                'success': True,
                'message': f'Настройка {setting_key} обновлена',
                'settings': settings,
                'sound_enabled': settings.get('sound', True)
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Не указаны ключ или значение настройки'
            }), 400

    except Exception as e:
        print(f"Ошибка обновления настроек: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/toggle_theme', methods=['POST'])
def toggle_theme():
    """Переключение темы (темная/светлая)"""
    try:
        settings = session.get('settings', load_settings())
        current_theme = settings.get('theme', 'dark')
        new_theme = 'light' if current_theme == 'dark' else 'dark'
        settings['theme'] = new_theme
        session['settings'] = settings
        save_settings(settings)

        return jsonify({
            'success': True,
            'message': f'Тема изменена на {new_theme}',
            'theme': new_theme
        })

    except Exception as e:
        print(f"Ошибка переключения темы: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/toggle_sound', methods=['POST'])
def toggle_sound():
    """Переключение звука"""
    try:
        settings = session.get('settings', load_settings())
        current_sound = settings.get('sound', True)
        new_sound = not current_sound
        settings['sound'] = new_sound
        session['settings'] = settings
        save_settings(settings)

        return jsonify({
            'success': True,
            'message': f'Звук {"включен" if new_sound else "выключен"}',
            'sound_enabled': new_sound
        })

    except Exception as e:
        print(f"Ошибка переключения звука: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/get_game_history', methods=['GET'])
def get_game_history():
    """Получение истории всех игр"""
    try:
        settings = session.get('settings', load_settings())
        history = settings.get('game_history', [])

        # Форматируем время для отображения
        for game in history:
            if 'start_time' in game:
                try:
                    dt = datetime.fromisoformat(game['start_time'].replace('Z', '+00:00'))
                    game['formatted_start_time'] = dt.strftime('%d.%m.%Y %H:%M')
                    game['date_only'] = dt.strftime('%d.%m.%Y')
                except:
                    game['formatted_start_time'] = game.get('start_time', 'Неизвестно')
                    game['date_only'] = 'Неизвестно'

            if 'end_time' in game:
                try:
                    dt = datetime.fromisoformat(game['end_time'].replace('Z', '+00:00'))
                    game['formatted_end_time'] = dt.strftime('%d.%m.%Y %H:%M')
                except:
                    game['formatted_end_time'] = game.get('end_time', 'Неизвестно')

        # Сортируем по времени начала (новые сверху)
        history.sort(key=lambda x: x.get('start_time', ''), reverse=True)

        return jsonify({
            'success': True,
            'history': history,
            'total_games': len(history)
        })

    except Exception as e:
        print(f"Ошибка получения истории: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/clear_game_history', methods=['POST'])
def clear_game_history():
    """Очистка истории игр"""
    try:
        settings = session.get('settings', load_settings())
        settings['game_history'] = []
        session['settings'] = settings
        save_settings(settings)

        return jsonify({
            'success': True,
            'message': 'История игр очищена'
        })

    except Exception as e:
        print(f"Ошибка очистки истории: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/start_game', methods=['POST'])
def start_game():
    """Начало новой игры"""
    session.clear()

    # Ждем загрузку модели если она еще не готова
    if not model_loaded.wait(timeout=30):
        return jsonify({
            'success': False,
            'error': 'AI модель еще загружается. Пожалуйста, подождите.',
            'status': 'loading'
        }), 503

    # Загружаем данные персонажа и контекст истории
    character_data = load_character_data()
    story_context_data = load_story_context()

    player_name = request.form.get('player_name', 'Игрок').strip() or 'Игрок'

    # Фиксированное имя персонажа - Алиса
    character_name = "Алиса"

    # Создаем ID для этой игровой сессии
    history_id = f"game_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    session['game_state'] = {
        'scene': 'start',
        'history': [],
        'character_name': character_name,
        'character_traits': {
            'name': character_name,
            'personality': character_data['personality'],
            'speech_style': character_data['speech_style'],
            'goals': character_data['goals'],
            'backstory': character_data.get('backstory', ''),
            'secrets': character_data.get('secrets', '')
        },
        'story_context': story_context_data.get('story_context',
                                                'Вы в цифровой реальности, где искусственный интеллект изучает человеческую природу через диалог.'),
        'player_name': player_name,
        'start_time': datetime.now().isoformat(),
        'history_id': history_id,
        'save_id': None,
        'possible_endings': story_context_data.get('possible_endings', [])
    }

    start_message = story_manager.get_start_message(
        player_name,
        session['game_state']['character_name'],
        session['game_state']['story_context']
    )

    session['game_state']['history'].append({
        'sender': 'system',
        'message': start_message,
        'timestamp': datetime.now().isoformat()
    })

    return jsonify({
        'success': True,
        'redirect': '/game'
    })


@app.route('/game')
def game():
    """Страница игры"""
    if 'game_state' not in session:
        return render_template('index.html')

    settings = session.get('settings', load_settings())

    return render_template('game.html',
                           game_state=session['game_state'],
                           settings=settings,
                           author=AUTHOR)


@app.route('/send_message', methods=['POST'])
def send_message():
    """Обработка сообщения от игрока"""
    if 'game_state' not in session:
        return jsonify({'error': 'Игра не начата'}), 400

    # Проверяем загрузку модели
    if not model_loaded.wait(timeout=5):
        return jsonify({
            'error': 'AI модель еще загружается. Попробуйте через 30 секунд.',
            'status': 'loading'
        }), 503

    player_message = request.json.get('message', '').strip()

    if not player_message:
        return jsonify({'error': 'Сообщение не может быть пустым'}), 400

    game_state = session['game_state']

    # Добавляем сообщение игрока в историю
    game_state['history'].append({
        'sender': 'player',
        'message': player_message,
        'timestamp': datetime.now().isoformat(),
        'scene': game_state.get('scene', 'start')
    })

    try:
        # Используем ИИ для генерации ответа
        ai_response = ai_model.generate_response(
            context=game_state,
            character_traits=game_state['character_traits'],
            player_message=player_message
        )

        # Добавляем ответ ИИ в историю
        game_state['history'].append({
            'sender': 'character',
            'character': game_state['character_name'],
            'message': ai_response,
            'timestamp': datetime.now().isoformat(),
            'scene': game_state.get('scene', 'start')
        })

        # Обновляем сцену
        new_scene = story_manager.update_scene_based_on_response(
            game_state['scene'],
            ai_response
        )

        game_state['scene'] = new_scene

        # Получаем информацию о сцене
        scene_info = story_manager.get_current_scene_info()
        game_state['scene_info'] = scene_info

        # Сохраняем обновленное состояние
        session['game_state'] = game_state

        return jsonify({
            'success': True,
            'ai_response': ai_response,
            'character': game_state['character_name'],
            'scene': game_state['scene'],
            'scene_info': scene_info,
            'suggestions': story_manager.get_scene_suggestions(player_message, game_state['character_traits'])
        })

    except Exception as e:
        print(f"Ошибка генерации: {str(e)}")
        traceback.print_exc()

        # Если ИИ не смог сгенерировать ответ, возвращаем ошибку
        return jsonify({
            'success': False,
            'error': 'Ошибка генерации ответа. Попробуйте еще раз.'
        }), 500


@app.route('/get_scene_info', methods=['GET'])
def get_scene_info():
    """Получение информации о текущей сцене"""
    if 'game_state' not in session:
        return jsonify({'error': 'Игра не начата'}), 400

    scene_info = story_manager.get_current_scene_info()

    return jsonify({
        'success': True,
        'scene_info': scene_info,
        'total_messages': len(session['game_state'].get('history', []))
    })


@app.route('/save_game', methods=['POST'])
def save_game():
    """Сохранение игры"""
    if 'game_state' not in session:
        return jsonify({'error': 'Игра не начата'}), 400

    try:
        game_state = session['game_state']

        # Создаем ID сохранения если его нет
        if not game_state.get('save_id'):
            save_id = f"save_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            game_state['save_id'] = save_id
            session['game_state'] = game_state
        else:
            save_id = game_state['save_id']

        # Подготовка данных для сохранения
        save_data = {
            'game_state': game_state,
            'story_manager_data': {
                'current_scene': story_manager.current_scene.id if story_manager.current_scene else 'start',
                'conversation_progress': story_manager.conversation_progress
            },
            'save_time': datetime.now().isoformat(),
            'save_id': save_id,
            'player_name': game_state.get('player_name', 'Игрок')
        }

        # Сохраняем в файл
        save_path = os.path.join(SAVES_DIR, f"{save_id}.json")
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)

        # Получаем список всех сохранений
        saves_list = get_saves_list()

        return jsonify({
            'success': True,
            'message': 'Игра сохранена!',
            'save_id': save_id,
            'saves': saves_list
        })

    except Exception as e:
        print(f"Ошибка сохранения: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Ошибка сохранения: {str(e)}'
        }), 500


@app.route('/load_game', methods=['POST'])
def load_game():
    """Загрузка сохраненной игры"""
    save_id = request.json.get('save_id')

    if not save_id:
        return jsonify({'error': 'ID сохранения не указан'}), 400

    try:
        save_path = os.path.join(SAVES_DIR, f"{save_id}.json")

        if not os.path.exists(save_path):
            return jsonify({'error': 'Сохранение не найдено'}), 404

        # Загружаем данные
        with open(save_path, 'r', encoding='utf-8') as f:
            save_data = json.load(f)

        # Восстанавливаем состояние игры
        session['game_state'] = save_data['game_state']

        # Восстанавливаем состояние story_manager
        story_manager_data = save_data.get('story_manager_data', {})
        if story_manager_data:
            # Находим текущую сцену
            current_scene_id = story_manager_data.get('current_scene', 'start')
            if current_scene_id in story_manager.scenes:
                story_manager.current_scene = story_manager.scenes[current_scene_id]

            # Восстанавливаем прогресс
            story_manager.conversation_progress = story_manager_data.get('conversation_progress', {
                'total_messages': 0,
                'player_messages': 0,
                'ai_messages': 0,
                'scene_changes': 0,
                'last_scene_change': None
            })

        return jsonify({
            'success': True,
            'message': 'Игра загружена!',
            'redirect': '/game'
        })

    except Exception as e:
        print(f"Ошибка загрузки: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Ошибка загрузки: {str(e)}'
        }), 500


@app.route('/get_saves', methods=['GET'])
def get_saves():
    """Получение списка сохранений"""
    try:
        saves_list = get_saves_list()
        return jsonify({
            'success': True,
            'saves': saves_list
        })
    except Exception as e:
        print(f"Ошибка получения списка сохранений: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Ошибка получения списка: {str(e)}'
        }), 500


def get_saves_list():
    """Получение списка всех сохранений"""
    saves = []

    if os.path.exists(SAVES_DIR):
        for filename in os.listdir(SAVES_DIR):
            if filename.endswith('.json'):
                save_path = os.path.join(SAVES_DIR, filename)
                try:
                    with open(save_path, 'r', encoding='utf-8') as f:
                        save_data = json.load(f)

                    save_id = save_data.get('save_id', filename.replace('.json', ''))
                    save_time = save_data.get('save_time', '')

                    # Парсим время
                    if save_time:
                        try:
                            dt = datetime.fromisoformat(save_time.replace('Z', '+00:00'))
                            formatted_time = dt.strftime('%d.%m.%Y %H:%M')
                        except:
                            formatted_time = save_time
                    else:
                        formatted_time = "Неизвестно"

                    saves.append({
                        'id': save_id,
                        'name': f"Сохранение от {formatted_time}",
                        'player_name': save_data.get('player_name', 'Игрок'),
                        'time': formatted_time,
                        'message_count': len(save_data.get('game_state', {}).get('history', [])),
                        'scene': save_data.get('game_state', {}).get('scene', 'start')
                    })
                except Exception as e:
                    print(f"Ошибка чтения файла {filename}: {e}")

    # Сортируем по времени (новые сверху)
    saves.sort(key=lambda x: x.get('time', ''), reverse=True)

    return saves


@app.route('/delete_save', methods=['POST'])
def delete_save():
    """Удаление сохранения"""
    save_id = request.json.get('save_id')

    if not save_id:
        return jsonify({'error': 'ID сохранения не указан'}), 400

    try:
        save_path = os.path.join(SAVES_DIR, f"{save_id}.json")

        if os.path.exists(save_path):
            os.remove(save_path)
            return jsonify({
                'success': True,
                'message': 'Сохранение удалено'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Сохранение не найдено'
            }), 404

    except Exception as e:
        print(f"Ошибка удаления: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Ошибка удаления: {str(e)}'
        }), 500


@app.route('/reset_game', methods=['POST'])
def reset_game():
    """Сброс игры"""
    if 'game_state' in session:
        # Сохраняем историю игры перед сбросом
        save_game_history(session['game_state'])

    session.clear()
    story_manager.reset_progress()
    return jsonify({'success': True, 'redirect': '/'})


@app.route('/get_conversation_stats', methods=['GET'])
def get_conversation_stats():
    """Получение статистики диалога"""
    try:
        if 'game_state' not in session:
            return jsonify({'error': 'Игра не начата'}), 400

        history = session['game_state'].get('history', [])
        player_msgs = [h for h in history if h['sender'] == 'player']
        ai_msgs = [h for h in history if h['sender'] == 'character']

        # Рассчитываем время игры
        start_time = datetime.fromisoformat(session['game_state'].get('start_time', datetime.now().isoformat()))
        active_duration = (datetime.now() - start_time).seconds // 60

        # Анализ тем
        topics = set()
        for msg in player_msgs[-10:]:
            msg_lower = msg['message'].lower()
            if 'игра' in msg_lower:
                topics.add('игры')
            if 'семья' in msg_lower:
                topics.add('семья')
            if 'работа' in msg_lower:
                topics.add('работа')
            if 'чувств' in msg_lower:
                topics.add('эмоции')
            if 'смысл' in msg_lower or 'жизнь' in msg_lower:
                topics.add('философия')

        return jsonify({
            'success': True,
            'stats': {
                'total_messages': len(history),
                'player_messages': len(player_msgs),
                'ai_messages': len(ai_msgs),
                'topics': list(topics),
                'active_duration': active_duration
            }
        })

    except Exception as e:
        print(f"Ошибка получения статистики: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/get_author_info', methods=['GET'])
def get_author_info():
    """Получение информации об авторе"""
    return jsonify({
        'success': True,
        'author': AUTHOR,
        'project': 'Визуальная новелла с ИИ',
        'version': '1.05',
        'year': '2026'  # Исправлен год на 2026
    })


@app.route('/get_author_info_modal', methods=['GET'])
def get_author_info_modal():
    """Получение информации об авторе для модального окна"""
    return jsonify({
        'success': True,
        'author': AUTHOR,
        'role': 'Разработчик и дизайнер',
        'email': 'support@visual-novel-ai.com',
        'version': '1.05',
        'year': '2026',  # Исправлен год на 2026
        'description': 'Проект "Визуальная новелла с ИИ" создан с использованием современных технологий искусственного интеллекта.'
    })


# МАРШРУТ ДЛЯ САУНДТРЕКА "POWDER SNOW PIANO ~Kazusa~"
@app.route('/powder-snow-piano.mp3')
def serve_powder_snow_piano():
    """Отдача саундтрека Powder Snow Piano ~Kazusa~"""
    try:
        print("🎹 Запрос саундтрека Powder Snow Piano...")

        # Проверяем разные возможные имена файлов
        possible_files = [
            'powder-snow-piano.mp3',
            'powder_snow_piano.mp3',
            'POWDER SNOW PIANO ~Kazusa~.mp3',
            'background-music.mp3'  # Резервный вариант
        ]

        for filename in possible_files:
            if os.path.exists(filename):
                print(f"✅ Найден файл: {filename}")
                return send_from_directory('.', filename, mimetype='audio/mpeg')

        # Если файл не найден, возвращаем ошибку
        print("❌ Файл саундтрека не найден")
        print("📁 Ищите файлы с именами:")
        print("   - powder-snow-piano.mp3")
        print("   - powder_snow_piano.mp3")
        print("   - POWDER SNOW PIANO ~Kazusa~.mp3")
        print("   - background-music.mp3")

        return Response(
            "Audio file not found. Please add powder-snow-piano.mp3 to the project root.",
            status=404,
            mimetype='text/plain'
        )

    except Exception as e:
        print(f"❌ Ошибка при отдаче аудио файла: {e}")
        return Response(
            "Audio file error",
            status=500,
            mimetype='text/plain'
        )


# Статические файлы для аудио (резервный путь)
@app.route('/static/audio/<filename>')
def serve_audio(filename):
    """Резервный маршрут для статических аудио файлов"""
    try:
        return send_from_directory('static/audio', filename)
    except:
        return Response("Audio file not found", status=404)


# Функция для проверки аудио файлов
def check_audio_files():
    """Проверка наличия аудио файлов"""
    print("\n🔍 Проверка аудио файлов...")

    # Список возможных имен файлов саундтрека
    possible_files = [
        'powder-snow-piano.mp3',
        'powder_snow_piano.mp3',
        'POWDER SNOW PIANO ~Kazusa~.mp3',
        'background-music.mp3'
    ]

    found_files = []
    for filename in possible_files:
        if os.path.exists(filename):
            file_size = os.path.getsize(filename)
            found_files.append((filename, file_size))

    if found_files:
        print("✅ Найдены аудио файлы:")
        for filename, size in found_files:
            print(f"   📁 {filename} ({size:,} байт, {size / 1024 / 1024:.2f} MB)")

        # Проверяем формат файлов
        for filename, size in found_files:
            try:
                with open(filename, 'rb') as f:
                    header = f.read(10)
                    if header[:3] == b'ID3' or header[:2] == b'\xFF\xFB':
                        print(f"   ✅ {filename}: Похож на MP3 файл")
                    else:
                        print(f"   ⚠️ {filename}: Неизвестный формат, проверьте что это MP3")
            except Exception as e:
                print(f"   ❌ {filename}: Ошибка чтения файла: {e}")
    else:
        print("❌ Аудио файлы не найдены!")
        print("📁 Поместите один из файлов в корень проекта:")
        print("   1. powder-snow-piano.mp3")
        print("   2. powder_snow_piano.mp3")
        print("   3. POWDER SNOW PIANO ~Kazusa~.mp3")
        print("   4. background-music.mp3")

    return len(found_files) > 0


# Очистка старых сохранений (автоматическая)
def cleanup_old_saves():
    """Очистка старых сохранений"""
    try:
        if not os.path.exists(SAVES_DIR):
            return

        saves = []
        for filename in os.listdir(SAVES_DIR):
            if filename.endswith('.json'):
                save_path = os.path.join(SAVES_DIR, filename)
                mtime = os.path.getmtime(save_path)
                saves.append((save_path, mtime))

        # Оставляем только последние 20 сохранений
        if len(saves) > 20:
            saves.sort(key=lambda x: x[1])  # Сортируем по времени создания
            for save_path, _ in saves[:-20]:  # Удаляем все кроме последних 20
                try:
                    os.remove(save_path)
                    print(f"🗑️ Удалено старое сохранение: {save_path}")
                except Exception as e:
                    print(f"❌ Ошибка удаления {save_path}: {e}")

    except Exception as e:
        print(f"❌ Ошибка очистки сохранений: {e}")


if __name__ == '__main__':
    print("=" * 60)
    print("🎹 ВИЗУАЛЬНАЯ НОВЕЛЛА С ИСКУССТВЕННЫМ ИНТЕЛЛЕКТОМ")
    print(f"👩‍💻 Автор: {AUTHOR}")
    print("=" * 60)
    print("🎵 САУНДТРЕК: POWDER SNOW PIANO ~Kazusa~")
    print("=" * 60)

    # Проверяем аудио файлы
    audio_available = check_audio_files()

    if audio_available:
        print("\n✅ Аудио система: ГОТОВА")
        print("🔊 Для использования саундтрека в HTML:")
        print('   <source src="{{ url_for(\'serve_powder_snow_piano\') }}" type="audio/mpeg">')
    else:
        print("\n⚠️ АУДИО СИСТЕМА: ТРЕБУЕТСЯ ФАЙЛ")
        print("📥 Скачайте саундтрек и поместите в корень проекта")

    print("=" * 60)
    print("🌐 Запуск сервера: http://localhost:5000")
    print("🎮 Главная страница: http://localhost:5000")
    print("🎵 Тест аудио: http://localhost:5000/powder-snow-piano.mp3")
    print("=" * 60)

    # Запускаем очистку старых сохранений при старте
    cleanup_old_saves()

    app.run(
        debug=True,
        port=5000,
        threaded=True,
        use_reloader=False
    )


# Временно добавьте этот маршрут в app.py для отладки
@app.route('/test-image')
def test_image():
    return f"""
    <h1>Проверка изображения</h1>
    <p>Путь: static/images/alice.png</p>
    <img src="/static/images/alice.png" style="max-width: 300px;">
    <p>Если изображение не видно, проверьте:</p>
    <ul>
        <li>Файл существует: {os.path.exists('static/images/alice.png')}</li>
        <li>Файл в папке: {os.listdir('static/images') if os.path.exists('static/images') else 'папка не существует'}</li>
    </ul>
    """