/**
 * Chat Module - DigiSF AutoDS Frontend
 * Handles chat interface and messaging
 */

const Chat = {
    messages: [],
    container: null,
    input: null,
    sendBtn: null,
    suggestions: null,
    
    /**
     * Initialize chat module
     */
    init() {
        this.container = document.getElementById('chat-messages');
        this.input = document.getElementById('chat-input');
        this.sendBtn = document.getElementById('send-btn');
        this.suggestions = document.getElementById('chat-suggestions');
        
        if (!this.container || !this.input) {
            console.error('Chat elements not found');
            return;
        }
        
        // Event listeners
        this.sendBtn.addEventListener('click', () => this.send());
        this.input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.send();
            }
        });
        
        // Suggestion chips
        this.suggestions.addEventListener('click', (e) => {
            if (e.target.classList.contains('suggestion-chip')) {
                this.input.value = e.target.dataset.prompt;
                this.send();
            }
        });
        
        this.addSystemMessage('👋 Welcome to DigiSF AutoDS! I\'m your autonomous data science assistant.');
        this.addSystemMessage('Upload a dataset to get started, or ask me questions about your data.');
    },
    
    /**
     * Add a message to the chat
     */
    addMessage(role, content, metadata = {}) {
        const message = {
            role,
            content,
            metadata,
            timestamp: new Date().toISOString(),
        };
        
        this.messages.push(message);
        this.renderMessage(message);
        this.scrollToBottom();
    },
    
    /**
     * Render a message
     */
    renderMessage(message) {
        const div = document.createElement('div');
        div.className = `message ${message.role}`;
        
        const header = document.createElement('div');
        header.className = 'message-header';
        header.innerHTML = `
            <span class="message-role">${message.role === 'user' ? 'You' : 'AI Assistant'}</span>
            <span class="message-time">${this.formatTime(message.timestamp)}</span>
        `;
        
        const content = document.createElement('div');
        content.className = 'message-content';
        content.innerHTML = this.formatContent(message.content);
        
        div.appendChild(header);
        div.appendChild(content);
        
        if (message.metadata && Object.keys(message.metadata).length > 0) {
            const meta = document.createElement('div');
            meta.className = 'message-metadata';
            meta.innerHTML = `<pre>${JSON.stringify(message.metadata, null, 2)}</pre>`;
            div.appendChild(meta);
        }
        
        this.container.appendChild(div);
    },
    
    /**
     * Add system message
     */
    addSystemMessage(content) {
        const div = document.createElement('div');
        div.className = 'message system';
        div.innerHTML = `<div class="message-content"><p>${content}</p></div>`;
        this.container.appendChild(div);
        this.scrollToBottom();
    },
    
    /**
     * Send message to API
     */
    async send() {
        const content = this.input.value.trim();
        if (!content) return;
        
        this.input.value = '';
        this.addMessage('user', content);
        
        // Show loading
        const loadingId = this.showLoading();
        
        try {
            const response = await Api.post('/chat', {
                message: content,
                context: {
                    messages: this.messages.slice(-10), // Send last 10 messages
                    dataset: window.App?.currentDataset,
                },
            });
            
            this.hideLoading(loadingId);
            
            if (response.status === 'success') {
                this.addMessage('assistant', response.response);
            } else {
                this.addMessage('assistant', 'Sorry, I encountered an error processing your request.');
            }
        } catch (error) {
            this.hideLoading(loadingId);
            this.addMessage('assistant', `Error: ${error.message}`);
        }
    },
    
    /**
     * Show loading indicator
     */
    showLoading() {
        const id = 'loading-' + Date.now();
        const div = document.createElement('div');
        div.className = 'message assistant loading';
        div.id = id;
        div.innerHTML = `
            <div class="message-content">
                <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;
        this.container.appendChild(div);
        this.scrollToBottom();
        return id;
    },
    
    /**
     * Hide loading indicator
     */
    hideLoading(id) {
        const el = document.getElementById(id);
        if (el) el.remove();
    },
    
    /**
     * Format message content
     */
    formatContent(content) {
        if (typeof content !== 'string') return content;
        
        // Handle code blocks
        content = content.replace(/```(\w+)?\n([\s\S]*?)```/g, (_, lang, code) => {
            return `<pre><code class="language-${lang || 'text'}">${this.escapeHtml(code.trim())}</code></pre>`;
        });
        
        // Handle inline code
        content = content.replace(/`([^`]+)`/g, '<code>$1</code>');
        
        // Handle bold
        content = content.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
        
        // Handle line breaks
        content = content.replace(/\n/g, '<br>');
        
        return content;
    },
    
    /**
     * Escape HTML
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },
    
    /**
     * Format timestamp
     */
    formatTime(timestamp) {
        const date = new Date(timestamp);
        return date.toLocaleTimeString('en-US', {
            hour: '2-digit',
            minute: '2-digit',
        });
    },
    
    /**
     * Scroll to bottom
     */
    scrollToBottom() {
        this.container.scrollTop = this.container.scrollHeight;
    },
    
    /**
     * Clear chat
     */
    clear() {
        this.container.innerHTML = '';
        this.messages = [];
    },
};

// Export
window.Chat = Chat;
