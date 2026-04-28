{% extends "base.html" %}

{% block title %}Игра - Визуальная новелла с ИИ{% endblock %}

{% block content %}
<div class="game-container">
    <!-- Основное игровое поле с фоном -->
    <div class="game-scene" id="game-scene">
        <!-- Фон сцены -->
        <div class="scene-background"></div>

        <!-- Имя персонажа сверху -->
        <div class="character-name-display">
            <span id="current-character">{{ game_state.character_name }}</span>
        </div>

        <!-- Спрайт персонажа -->
        <div class="character-sprite">
            <i class="fas fa-robot"></i>
        </div>
    </div>

    <!-- Панель диалога внизу -->
    <div class="dialogueы-panel">
        <!-- Окно текста диалога -->
        <div class="dialogue-window">
            <div class="speaker-name" id="speaker-name">
                {{ game_state.character_name }}
            </div>
            <div class="dialogue-text-container">
                <div class="dialogue-text" id="dialogue-text">
                    {% if game_state.history %}
                        {% set last_entry = game_state.history[-1] %}
                        {{ last_entry.message }}
                    {% else %}
                        Привет! Я {{ game_state.character_name }}. Давайте начнем наше приключение!
                    {% endif %}
                </div>
                <!-- Кнопка прокрутки вниз (только для длинных текстов) -->
                <button class="scroll-down-btn" id="scroll-down-btn" style="display: none;">
                    <i class="fas fa-chevron-down"></i>
                </button>
            </div>
        </div>

        <!-- Панель управления -->
        <div class="dialogue-controls">
            <div class="input-container">
                <div class="typing-indicator" id="typing-indicator" style="display: none;">
                    <div class="typing-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                    <span>{{ game_state.character_name }} печатает...</span>
                </div>

                <form id="message-form">
                    <div class="input-group">
                        <input
                            type="text"
                            id="message-input"
                            placeholder="Введите ваш ответ..."
                            autocomplete="off"
                            maxlength="500"
                            autofocus
                        >
                        <button type="submit" id="send-btn">
                            <i class="fas fa-paper-plane"></i>
                        </button>
                    </div>
                </form>
            </div>

            <div class="control-buttons">
                <button id="character-info-btn" class="control-btn" title="Информация о персонаже">
                    <i class="fas fa-user"></i> Персонаж
                </button>
                <button id="save-game-btn" class="control-btn" title="Сохранить игру">
                    <i class="fas fa-save"></i> Сохранить
                </button>
                <button id="load-game-btn" class="control-btn" title="Загрузить игру">
                    <i class="fas fa-folder-open"></i> Загрузить
                </button>
                <button id="new-game-btn" class="control-btn" title="Новая игра">
                    <i class="fas fa-redo"></i> Новая игра
                </button>
            </div>
        </div>
    </div>
</div>

<!-- Модальное окно истории -->
<div id="history-modal" class="modal">
    <div class="modal-content history-modal">
        <div class="modal-header">
            <h3><i class="fas fa-history"></i> История диалога</h3>
            <button class="close-modal">&times;</button>
        </div>
        <div class="modal-body">
            <div class="history-list" id="history-list">
                {% for entry in game_state.history %}
                    <div class="history-entry {{ entry.sender }}-entry">
                        <div class="history-header">
                            <div class="history-sender">
                                {% if entry.sender == 'player' %}
                                    <i class="fas fa-user"></i> {{ game_state.player_name }}
                                {% elif entry.sender == 'character' %}
                                    <i class="fas fa-robot"></i> {{ entry.character }}
                                {% endif %}
                            </div>
                            <div class="history-time">{{ entry.timestamp[11:16] }}</div>
                        </div>
                        <div class="history-message">{{ entry.message }}</div>
                    </div>
                {% else %}
                    <p class="no-history">История диалога пуста</p>
                {% endfor %}
            </div>
        </div>
    </div>
</div>

<script>
// Инициализация переменных
const gameState = {{ game_state|tojson }};
let gameStartTime = new Date('{{ game_state.start_time }}');

// Функция для форматирования времени
function updateGameTime() {
    const now = new Date();
    const diff = Math.floor((now - gameStartTime) / 1000);
    const minutes = Math.floor(diff / 60);
    const seconds = diff % 60;
    return `${minutes}:${seconds.toString().padStart(2, '0')}`;
}

// Функция для проверки необходимости скролла
function checkTextOverflow() {
    const textContainer = document.querySelector('.dialogue-text-container');
    const textElement = document.getElementById('dialogue-text');
    const scrollButton = document.getElementById('scroll-down-btn');

    if (textElement && textContainer) {
        // Проверяем, превышает ли высота текста высоту контейнера
        if (textElement.scrollHeight > textContainer.clientHeight) {
            textContainer.classList.add('has-scroll');
            scrollButton.style.display = 'flex';
        } else {
            textContainer.classList.remove('has-scroll');
            scrollButton.style.display = 'none';
        }
    }
}

// Прокрутка вниз для длинных текстов
function scrollToTextBottom() {
    const textContainer = document.querySelector('.dialogue-text-container');
    if (textContainer) {
        textContainer.scrollTop = textContainer.scrollHeight;
    }
}

// Показ текущего диалога
function updateDialogueDisplay() {
    if (gameState.history.length > 0) {
        const lastEntry = gameState.history[gameState.history.length - 1];
        const dialogueText = document.getElementById('dialogue-text');

        if (dialogueText) {
            dialogueText.textContent = lastEntry.message;

            // Добавляем переносы строк для лучшего отображения
            dialogueText.innerHTML = lastEntry.message.replace(/\n/g, '<br>');

            let speakerName = '';
            if (lastEntry.sender === 'player') {
                speakerName = gameState.player_name;
            } else if (lastEntry.sender === 'character') {
                speakerName = lastEntry.character || gameState.character_name;
            }

            document.getElementById('speaker-name').textContent = speakerName;
            document.getElementById('current-character').textContent = speakerName;

            // Проверяем переполнение после обновления текста
            setTimeout(checkTextOverflow, 100);
        }
    }
}

// Обновление информации в модальном окне персонажа
window.updateCharacterModalData = function() {
    const modalName = document.getElementById('modal-character-name');
    const modalPersonality = document.getElementById('modal-character-personality');
    const modalSpeech = document.getElementById('modal-character-speech');
    const modalScene = document.getElementById('modal-scene');
    const modalMessageCount = document.getElementById('modal-message-count');
    const modalGameTime = document.getElementById('modal-game-time');

    if (modalName) modalName.textContent = gameState.character_name;
    if (modalPersonality) modalPersonality.textContent = gameState.character_traits.personality;
    if (modalSpeech) modalSpeech.textContent = gameState.character_traits.speech_style;
    if (modalScene) modalScene.textContent = gameState.scene;
    if (modalMessageCount) modalMessageCount.textContent = gameState.history.length;
    if (modalGameTime) modalGameTime.textContent = updateGameTime();
};

// Отправка сообщения
document.getElementById('message-form').addEventListener('submit', function(e) {
    e.preventDefault();
    const messageInput = document.getElementById('message-input');
    const message = messageInput.value.trim();

    if (!message) return;

    // Показать индикатор набора
    const typingIndicator = document.getElementById('typing-indicator');
    if (typingIndicator) {
        typingIndicator.style.display = 'flex';
    }

    // Отправить сообщение
    fetch('/send_message', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: message })
    })
    .then(response => response.json())
    .then(data => {
        if (typingIndicator) {
            typingIndicator.style.display = 'none';
        }

        if (data.success) {
            // Обновить состояние игры
            gameState.history.push({
                sender: 'player',
                message: message,
                timestamp: new Date().toISOString()
            });

            gameState.history.push({
                sender: 'character',
                character: data.character || gameState.character_name,
                message: data.ai_response,
                timestamp: new Date().toISOString()
            });

            // Обновить отображение
            updateDialogueDisplay();

            // Обновить информацию в модальном окне
            window.updateCharacterModalData();

            // Очистить поле ввода
            messageInput.value = '';
            messageInput.focus();

            // Автоматическая прокрутка для длинных текстов
            setTimeout(scrollToTextBottom, 100);
        } else {
            console.error('Error:', data.error);
        }
    })
    .catch(error => {
        if (typingIndicator) {
            typingIndicator.style.display = 'none';
        }
        console.error('Error:', error);
    });
});

// Инициализация
document.addEventListener('DOMContentLoaded', function() {
    // Обработчики кнопок
    const characterBtn = document.getElementById('character-info-btn');
    const saveBtn = document.getElementById('save-game-btn');
    const loadBtn = document.getElementById('load-game-btn');
    const newGameBtn = document.getElementById('new-game-btn');
    const scrollDownBtn = document.getElementById('scroll-down-btn');

    if (characterBtn) {
        characterBtn.addEventListener('click', function() {
            window.updateCharacterModalData();
            document.getElementById('character-modal').style.display = 'flex';
        });
    }

    if (saveBtn) {
        saveBtn.addEventListener('click', async function() {
            const btn = this;
            const originalHTML = btn.innerHTML;

            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
            btn.disabled = true;

            try {
                const response = await fetch('/save_game', {
                    method: 'POST'
                });

                const data = await response.json();

                if (data.success) {
                    showNotification('Игра успешно сохранена!', 'success');
                } else {
                    alert(data.error || 'Ошибка сохранения');
                }
            } catch (error) {
                console.error('Ошибка сохранения:', error);
                alert('Ошибка подключения к серверу');
            } finally {
                btn.innerHTML = '<i class="fas fa-save"></i> Сохранить';
                btn.disabled = false;
            }
        });
    }

    if (loadBtn) {
        loadBtn.addEventListener('click', function() {
            document.getElementById('load-modal').style.display = 'flex';
            loadSavesList();
        });
    }

    if (newGameBtn) {
        newGameBtn.addEventListener('click', function() {
            if (confirm('Начать новую игру? Текущий прогресс будет потерян.')) {
                fetch('/reset_game', {
                    method: 'POST'
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        window.location.href = data.redirect || '/';
                    }
                })
                .catch(error => {
                    console.error('Ошибка сброса:', error);
                    alert('Ошибка подключения к серверу');
                });
            }
        });
    }

    if (scrollDownBtn) {
        scrollDownBtn.addEventListener('click', scrollToTextBottom);
    }

    // Проверяем размер текста при загрузке и изменении размера окна
    checkTextOverflow();
    window.addEventListener('resize', checkTextOverflow);

    // Обновление времени каждую минуту
    setInterval(() => {
        window.updateCharacterModalData();
    }, 60000);

    // Первоначальное обновление
    window.updateCharacterModalData();
    updateDialogueDisplay();

    // Фокус на поле ввода
    const messageInput = document.getElementById('message-input');
    if (messageInput) {
        messageInput.focus();
    }
});

</script>
{% endblock %}