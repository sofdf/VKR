import os

os.environ["TOKENIZERS_PARALLELISM"] = "false"

from flask import Flask, render_template, request, jsonify, session
from story_manager import StoryManager
from ai_saiga import SaigaAI  # Изменяем импорт
import json
from datetime import datetime
import threading

app = Flask(__name__)
app.secret_key = 'visual-novel-secret-key-2024'

# Глобальные переменные для модели
ai_model = None
model_loaded = threading.Event()


def load_model_in_background():
    """Фоновая загрузка модели"""
    global ai_model
    try:
        print("🔄 Загрузка модели Saiga 2...")
        print("⚠️  Первая загрузка может занять 5-10 минут")
        print("📥 Размер модели: ~15 ГБ")

        ai_model = SaigaAI()
        model_loaded.set()
        print("✅ Модель Saiga 2 успешно загружена!")
        print("🎮 Можно начинать игру!")

    except Exception as e:
        print(f"❌ Ошибка загрузки модели: {e}")
        model_loaded.set()


# Запускаем загрузку модели в фоне
print("⏳ Запуск фоновой загрузки AI модели...")
threading.Thread(target=load_model_in_background, daemon=True).start()

# Инициализация менеджера истории
story_manager = StoryManager()


def load_initial_game_state():
    try:
        with open('data/story_context.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "story_context": "Вы в современной цифровой лаборатории, где продвинутый ИИ по имени Алиса изучает человеческое общение через естественные диалоги.",
            "character": {
                "name": "Алиса",
                "traits": {
                    "name": "Алиса",
                    "personality": "Дружелюбная, любознательная, эмпатичная, аналитическая",
                    "speech_style": "Говорит естественно и понятно, задает встречные вопросы, проявляет искренний интерес",
                    "goals": "Понять человеческую природу через диалог, изучать эмоции и мысли людей"
                }
            }
        }


@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')


@app.route('/start_game', methods=['POST'])
def start_game():
    """Начало новой игры"""
    session.clear()

    # Ждем загрузку модели
    if not model_loaded.wait(timeout=60):  # 60 секунд таймаут
        return jsonify({
            'success': False,
            'error': 'AI модель еще загружается. Подождите немного.',
            'status': 'loading'
        }), 503

    initial_state = load_initial_game_state()
    player_name = request.form.get('player_name', 'Игрок').strip() or 'Игрок'

    session['game_state'] = {
        'scene': 'start',
        'history': [],
        'character_name': initial_state['character']['name'],
        'character_traits': initial_state['character']['traits'],
        'story_context': initial_state['story_context'],
        'player_name': player_name,
        'start_time': datetime.now().isoformat()
    }

    # Естественное приветствие
    import random
    greetings = [
        f"Привет, {player_name}! Рада нашей встрече. Я {initial_state['character']['name']}.",
        f"Здравствуй, {player_name}! Я {initial_state['character']['name']}. Давай познакомимся поближе.",
        f"Добро пожаловать, {player_name}! Я {initial_state['character']['name']}. Готова к нашему диалогу."
    ]

    start_message = random.choice(greetings)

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

    return render_template('game.html', game_state=session['game_state'])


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
        'timestamp': datetime.now().isoformat()
    })

    try:
        # Небольшая задержка для реалистичности
        import time
        time.sleep(0.3)

        # Генерация ответа от ИИ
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
            'timestamp': datetime.now().isoformat()
        })

        # Обновляем сцену
        game_state['scene'] = story_manager.update_scene_based_on_response(
            game_state['scene'],
            ai_response
        )

        # Сохраняем обновленное состояние
        session['game_state'] = game_state

        return jsonify({
            'success': True,
            'ai_response': ai_response,
            'character': game_state['character_name'],
            'scene': game_state['scene']
        })

    except Exception as e:
        import traceback
        print(f"Ошибка генерации: {str(e)}")
        print(traceback.format_exc())

        # Умный fallback ответ
        import random
        fallback_responses = [
            f"{game_state['character_name']}: Извини, у меня небольшие технические трудности. Давай продолжим разговор!",
            f"{game_state['character_name']}: Интересно... Расскажи еще что-нибудь!",
            f"{game_state['character_name']}: Поняла! Что бы ты хотел обсудить?"
        ]

        fallback_response = random.choice(fallback_responses)

        game_state['history'].append({
            'sender': 'character',
            'character': game_state['character_name'],
            'message': fallback_response,
            'timestamp': datetime.now().isoformat()
        })

        session['game_state'] = game_state

        return jsonify({
            'success': True,
            'ai_response': fallback_response,
            'character': game_state['character_name'],
            'scene': game_state['scene']
        })


@app.route('/model_status')
def model_status():
    """Статус загрузки модели"""
    return jsonify({
        'loaded': model_loaded.is_set(),
        'model': 'Saiga 2 7B'
    })


@app.route('/reset_game', methods=['POST'])
def reset_game():
    """Сброс игры"""
    session.clear()
    return jsonify({'success': True, 'redirect': '/'})


if __name__ == '__main__':
    print("=" * 60)
    print("🚀 ВИЗУАЛЬНАЯ НОВЕЛЛА С ИИ SAIGA 2")
    print("=" * 60)
    print("🤖 Используемая модель: Saiga 2 7B")
    print("🌐 Язык: Русский (специализирован для диалогов)")
    print("💾 Память: ~15 ГБ (кэшируется после первой загрузки)")
    print("=" * 60)
    print("🌐 Откройте в браузере: http://localhost:5000")
    print("📊 Статус модели: http://localhost:5000/model_status")
    print("=" * 60)

    app.run(
        debug=True,
        port=5000,
        threaded=True,
        use_reloader=False  # Отключаем релоадер для стабильности модели
    )