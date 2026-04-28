// Инициализация игры
document.addEventListener('DOMContentLoaded', function() {
    initializeGame();
    setupEventListeners();
    startGameTimer();
});

function initializeGame() {
    console.log('🎮 Игра инициализирована');
    
    // Установка начального фона
    setBackground('cyber');
    
    // Прокрутка чата вниз
    scrollChatToBottom();
    
    // Обновление статистики
    updateStatistics();
}

function setupEventListeners() {
    // Отправка сообщения
    const messageForm = document.getElementById('message-form');
    const messageInput = document.getElementById('message-input');
    
    messageForm.addEventListener('submit', function(e) {
        e.preventDefault();
        const message = messageInput.value.trim();
        
        if (message) {
            sendMessage(message);
            messageInput.value = '';
            messageInput.focus();
        }
    });
    
    // Быстрая отправка по Enter
    messageInput.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            messageForm.dispatchEvent(new Event('submit'));
        }
    });
    
    // Кнопка сюжета
    const storyBtn = document.getElementById('story-btn');
    const storyModal = document.getElementById('story-modal');
    const closeStoryBtn = document.getElementById('close-story');
    
    storyBtn.addEventListener('click', function() {
        storyModal.style.display = 'flex';
    });
    
    closeStoryBtn.addEventListener('click', function() {
        storyModal.style.display = 'none';
    });
    
    // Закрытие модального окна при клике вне его
    storyModal.addEventListener('click', function(e) {
        if (e.target === storyModal) {
            storyModal.style.display = 'none';
        }
    });
    
    // Управление игрой
    document.getElementById('save-game-btn').addEventListener('click', saveGame);
    document.getElementById('new-game-btn').addEventListener('click', resetGame);
    
    // Фокус на поле ввода при загрузке
    messageInput.focus();
}

// Функции игры
function sendMessage(message) {
    if (!message.trim()) return;
    
    // Добавление сообщения игрока в чат
    addMessageToChat('player', message);
    
    // Показать индикатор набора
    showTypingIndicator();
    
    // Отправить на сервер
    fetch('/send_message', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: message })
    })
    .then(response => response.json())
    .then(data => {
        hideTypingIndicator();
        
        if (data.success) {
            // Добавить ответ ИИ
            addMessageToChat('character', data.ai_response);
            
            // Обновить статистику
            updateStatistics();
            
            // Обновить сцену если изменилась
            if (data.scene) {
                updateScene(data.scene);
            }
        } else {
            showError(data.error || 'Ошибка при отправке сообщения');
        }
    })
    .catch(error => {
        hideTypingIndicator();
        console.error('Error:', error);
        showError('Ошибка соединения с сервером');
    });
}

function addMessageToChat(sender, message) {
    const chatHistory = document.getElementById('chat-history');
    const now = new Date();
    const timeString = now.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
    
    let senderName, icon, messageClass;
    
    if (sender === 'player') {
        senderName = gameData.playerName;
        icon = 'fa-user';
        messageClass = 'player-message';
    } else if (sender === 'character') {
        senderName = gameData.characterName;
        icon = 'fa-robot';
        messageClass = 'character-message';
    }
    
    const messageHtml = `
        <div class="message ${messageClass}">
            <div class="message-sender">
                <i class="fas ${icon}"></i> ${senderName}
            </div>
            <div class="message-text">${escapeHtml(message)}</div>
            <div class="message-time">${timeString}</div>
        </div>
    `;
    
    chatHistory.insertAdjacentHTML('beforeend', messageHtml);
    scrollChatToBottom();
}

function scrollChatToBottom() {
    const chatHistory = document.getElementById('chat-history');
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

function showTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    indicator.style.display = 'flex';
    scrollChatToBottom();
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    indicator.style.display = 'none';
}

function setBackground(bgType) {
    const background = document.getElementById('game-background');
    background.setAttribute('data-bg', bgType);
}

function startGameTimer() {
    const timerElement = document.getElementById('game-time');
    
    function updateTimer() {
        const now = new Date();
        const diff = Math.floor((now - gameData.startTime) / 1000);
        const minutes = Math.floor(diff / 60);
        const seconds = diff % 60;
        
        timerElement.textContent = 
            `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }
    
    updateTimer();
    setInterval(updateTimer, 1000);
}

function updateStatistics() {
    const messageCount = document.querySelectorAll('.message').length;
    document.getElementById('message-count').textContent = messageCount;
}

function updateScene(scene) {
    const sceneBadge = document.querySelector('.scene-badge');
    if (sceneBadge) {
        sceneBadge.textContent = scene;
        sceneBadge.style.animation = 'none';
        setTimeout(() => {
            sceneBadge.style.animation = 'pulse 1s';
        }, 10);
    }
}

function saveGame() {
    fetch('/save_game', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Игра сохранена!');
        } else {
            showError(data.error || 'Ошибка сохранения');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showError('Ошибка соединения');
    });
}

function resetGame() {
    if (confirm('Начать новую игру? Текущий прогресс будет потерян.')) {
        fetch('/reset_game', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            window.location.href = data.redirect;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showError('Ошибка сброса');
    });
    }
}

// Вспомогательные функции
function showNotification(message) {
    const notification = document.createElement('div');
    notification.className = 'notification';
    notification.textContent = message;
    
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #4CAF50;
        color: white;
        padding: 12px 18px;
        border-radius: 8px;
        z-index: 1000;
        animation: slideInRight 0.3s ease;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        font-size: 0.9rem;
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 2000);
}

function showError(message) {
    const error = document.createElement('div');
    error.className = 'error';
    error.textContent = message;
    
    error.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #f44336;
        color: white;
        padding: 12px 18px;
        border-radius: 8px;
        z-index: 1000;
        animation: slideInRight 0.3s ease;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        font-size: 0.9rem;
    `;
    
    document.body.appendChild(error);
    
    setTimeout(() => {
        error.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            document.body.removeChild(error);
        }, 300);
    }, 3000);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Анимации для CSS
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.05); }
    }
`;
document.head.appendChild(style);