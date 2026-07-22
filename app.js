const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const messagesWrapper = document.getElementById('messages-wrapper');
const welcomeScreen = document.getElementById('welcome-screen');
const chatContainer = document.getElementById('chat-container');
const projectPathInput = document.getElementById('project-path');
const projectStatus = document.getElementById('project-status');
const projectBadge = document.getElementById('project-badge');
const projectBadgeName = document.getElementById('project-badge-name');

let currentProject = '';

// Auto-resize textarea
userInput.addEventListener('input', function() {
    this.style.height = '44px';
    if (this.value.trim() !== '') {
        sendBtn.classList.add('active');
    } else {
        sendBtn.classList.remove('active');
    }
    const newHeight = Math.min(this.scrollHeight, 200);
    if (newHeight > 44) {
        this.style.height = newHeight + 'px';
    }
});

// Handle enter key (shift+enter for new line)
userInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

sendBtn.addEventListener('click', sendMessage);

// ─────────────────────────────────────────
// Project Management
// ─────────────────────────────────────────

function setProject() {
    const path = projectPathInput.value.trim();
    if (!path) return;

    // Call backend to validate and set the project
    fetch('/api/project', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path: path })
    })
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            projectStatus.textContent = '❌ ' + data.error;
            projectStatus.style.color = '#ff6b6b';
        } else {
            currentProject = data.path;
            const folderName = data.path.split('\\').pop() || data.path.split('/').pop();
            projectStatus.textContent = '✅ ' + folderName;
            projectStatus.style.color = '#51cf66';
            
            // Show badge in topbar
            projectBadge.style.display = 'flex';
            projectBadgeName.textContent = folderName;

            // Save to localStorage
            localStorage.setItem('projectPath', data.path);
        }
    })
    .catch(() => {
        projectStatus.textContent = '❌ Server not responding';
        projectStatus.style.color = '#ff6b6b';
    });
}

// Load saved project on page load
window.addEventListener('DOMContentLoaded', () => {
    const saved = localStorage.getItem('projectPath');
    if (saved) {
        projectPathInput.value = saved;
        setProject();
    }
});

// ─────────────────────────────────────────
// Chat
// ─────────────────────────────────────────

function newChat() {
    fetch('/api/reset', { method: 'POST' });
    messagesWrapper.innerHTML = '';
    welcomeScreen.style.display = '';
}

function startChat(initialMessage) {
    userInput.value = initialMessage;
    sendBtn.classList.add('active');
    sendMessage();
}

function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    if (welcomeScreen.style.display !== 'none') {
        welcomeScreen.style.display = 'none';
    }

    addMessage(text, 'user');
    
    userInput.value = '';
    userInput.style.height = '44px';
    sendBtn.classList.remove('active');

    const loadingId = 'loading-' + Date.now();
    addMessage('<i class="fa-solid fa-circle-notch fa-spin"></i> Thinking...', 'ai', loadingId);

    fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text })
    })
    .then(response => response.json())
    .then(data => {
        const el = document.getElementById(loadingId);
        if (el) el.remove();
        
        if (data.error) {
            addMessage('Error: ' + data.error, 'ai');
        } else {
            addMessage(data.response, 'ai');
        }
    })
    .catch(error => {
        const el = document.getElementById(loadingId);
        if (el) el.remove();
        addMessage('Network Error: Could not connect to the local server. Is it running?', 'ai');
    });
}

function addMessage(text, sender, id = null) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', sender);
    if (id) {
        messageDiv.id = id;
    }

    let innerHTML = '';
    
    if (sender === 'ai') {
        innerHTML += `
            <div class="ai-icon"><i class="fa-solid fa-sparkles"></i></div>
            <div class="message-content">${formatText(text)}</div>
        `;
    } else {
        innerHTML += `
            <div class="message-content">${formatText(text)}</div>
        `;
    }

    messageDiv.innerHTML = innerHTML;
    messagesWrapper.appendChild(messageDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Format text: handle code blocks, newlines
function formatText(text) {
    // Escape HTML first (except for loading spinner)
    if (text.includes('fa-circle-notch')) return text;
    
    let formatted = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
    
    // Code blocks: ```lang\ncode\n```
    formatted = formatted.replace(/```(\w*)\n([\s\S]*?)```/g, 
        '<pre><code class="language-$1">$2</code></pre>');
    
    // Inline code: `code`
    formatted = formatted.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Bold: **text**
    formatted = formatted.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    
    // Newlines
    formatted = formatted.replace(/\n/g, '<br>');
    
    return formatted;
}
