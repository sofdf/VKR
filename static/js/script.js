// Основные функции игры

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация элементов интерфейса
    initializeGame();

    // Обработка отправки сообщений
    const messageForm = document.getElementById('message-form');
    if (messageForm) {
        messageForm.addEventListener('submit', handleMessageSubmit);
    }

    // Кнопка сохранения
    const saveBtn = document.getElementById('save-game-btn');
    if (saveBtn) {
        saveBtn.addEventListener('click', saveGame);
    }

    // Кнопка новой игры
    const newGameBtn = document.getElementById('new-game-btn');
    if (newGameBtn) {
        newGameBtn.addEventListener('click', resetGame);
    }

    // Фокус на поле ввода
    const messageInput = document.getElementById('message-input');
    if (messageInput) {
        messageInput.focus();
    }

    // Автоматическая прокрутка к последнему сообщению
    scrollToBottom();
});

function initializeGame() {
    console.log('Игра инициализирована');

    // Обновление статистики
    updateMessageCount();

    // Автоматическое сохранение каждые 5 минут
    setInterval(autoSave, 5 * 60 * 1000);
}

function handleMessageSubmit(e) {
    e.preventDefault();

    const messageInput = document.getElementById('message-input');
    const message = messageInput.value.trim();

    if (!message) return;

    // Отображение сообщения игрока
    addMessageToHistory('player', message);

    // Очистка поля ввода
    messageInput.value = '';

    // Показать индикатор набора текста
    showTypingIndicator();

    // Отправить сообщение на сервер
    sendMessageToAI(message);
}

function sendMessageToAI(message) {
    fetch('/send_message', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ message: message })
    })
    .then(response => response.json())
    .then(data => {
        // Скрыть индикатор набора текста
        hideTypingIndicator();

        if (data.success) {
            // Добавить ответ ИИ в историю
            addMessageToHistory('character', data.ai_response, data.character);

            // Обновить сцену
            updateScene(data.scene);

            // Обновить статистику
            updateMessageCount();

            // Воспроизвести звук уведомления
            playNotificationSound();
        } else {
            showError(data.error || 'Произошла ошибка при генерации ответа');
        }
    })
    .catch(error => {
        hideTypingIndicator();
        console.error('Error:', error);
        showError('Ошибка соединения с сервером');
    });
}

function addMessageToHistory(sender, message, character = null) {
    const historyDiv = document.getElementById('dialogue-history');
    const now = new Date();
    const timeString = now.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});

    let senderName = 'Игрок';
    let icon = 'fa-user';

    if (sender === 'character') {
        senderName = character || 'Персонаж';
        icon = 'fa-robot';
    } else if (sender === 'system') {
        senderName = 'Система';
        icon = 'fa-info-circle';
    }

    const messageHtml = `
        <div class="message ${sender}-message">
            <div class="message-header">
                <strong><i class="fas ${icon}"></i> ${senderName}</strong>
                <span class="message-time">${timeString}</span>
            </div>
            <div class="message-content">${escapeHtml(message)}</div>
        </div>
    `;

    historyDiv.insertAdjacentHTML('beforeend', messageHtml);
    scrollToBottom();
}

function scrollToBottom() {
    const historyDiv = document.getElementById('dialogue-history');
    if (historyDiv) {
        historyDiv.scrollTop = historyDiv.scrollHeight;
    }
}

function showTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.style.display = 'flex';
        scrollToBottom();
    }
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
        indicator.style.display = 'none';
    }
}

function updateMessageCount() {
    const historyDiv = document.getElementById('dialogue-history');
    if (historyDiv) {
        const messageCount = historyDiv.querySelectorAll('.message').length;
        const countElement = document.getElementById('message-count');
        if (countElement) {
            countElement.textContent = messageCount;
        }
    }
}

function updateScene(scene) {
    const sceneElement = document.querySelector('.scene-badge');
    if (sceneElement) {
        sceneElement.textContent = scene;

        // Анимация обновления сцены
        sceneElement.style.transform = 'scale(1.2)';
        setTimeout(() => {
            sceneElement.style.transform = 'scale(1)';
        }, 300);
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
            showNotification('Игра сохранена успешно!');
        } else {
            showError(data.error || 'Ошибка при сохранении');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showError('Ошибка соединения с сервером');
    });
}

function autoSave() {
    console.log('Автосохранение...');
    saveGame();
}

function resetGame() {
    if (confirm('Вы уверены, что хотите начать новую игру? Текущий прогресс будет потерян.')) {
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
            showError('Ошибка при сбросе игры');
        });
    }
}

function showNotification(message) {
    // Создание уведомления
    const notification = document.createElement('div');
    notification.className = 'notification';
    notification.textContent = message;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #00b894;
        color: white;
        padding: 15px 20px;
        border-radius: 8px;
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;

    document.body.appendChild(notification);

    // Удаление уведомления через 3 секунды
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            document.body.removeChild(notification);
        }, 300);
    }, 3000);
}

function showError(message) {
    const error = document.createElement('div');
    error.className = 'error';
    error.textContent = message;
    error.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #e17055;
        color: white;
        padding: 15px 20px;
        border-radius: 8px;
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;

    document.body.appendChild(error);

    setTimeout(() => {
        error.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            document.body.removeChild(error);
        }, 300);
    }, 5000);
}

function playNotificationSound() {
    // Простой звук уведомления
    try {
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);

        oscillator.frequency.value = 800;
        oscillator.type = 'sine';

        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);

        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.5);
    } catch (e) {
        console.log('Аудио контекст не поддерживается');
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Анимации для CSS
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }

    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);