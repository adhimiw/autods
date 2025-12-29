/**
 * AutoDS Platform - Main Application JavaScript
 * Handles file uploads, chat interactions, analysis, and visualizations
 */

// ============================================================================
// Application State Management
// ============================================================================

const AppState = {
    currentTab: 'upload',
    currentStep: 'upload',
    isConnected: false,
    currentSession: null,
    analysisProgress: 0,
    uploadedFile: null,
    chatHistory: [],
    websocket: null,
    vizChart: null,
    datasetColumns: [],
    savedVisualizations: []
};

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Format timestamp for display
 */
function formatTime(date) {
    return new Intl.DateTimeFormat('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    }).format(date);
}

/**
 * Format file size for display
 */
function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
}

/**
 * Show notification to user
 */
function showNotification(message, type = 'info') {
    const container = document.getElementById('notification-container');
    if (!container) return;

    const notification = document.createElement('div');
    notification.className = `notification ${type}`;

    const icons = {
        success: '✓',
        error: '✗',
        info: 'ℹ',
        warning: '⚠'
    };

    notification.innerHTML = `
        <span class="notification-icon">${icons[type] || icons.info}</span>
        <span class="notification-message">${message}</span>
    `;

    container.appendChild(notification);

    setTimeout(() => {
        notification.classList.add('fade-out');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

/**
 * Switch between tabs
 */
function switchTab(tabName) {
    const tabs = document.querySelectorAll('.nav-tab');
    const panes = document.querySelectorAll('.tab-pane');

    tabs.forEach(tab => {
        tab.classList.remove('active');
        if (tab.dataset.tab === tabName) {
            tab.classList.add('active');
        }
    });

    panes.forEach(pane => {
        pane.classList.remove('active');
        if (pane.id === `${tabName}-section`) {
            pane.classList.add('active');
        }
    });

    AppState.currentTab = tabName;
}

// ============================================================================
// Tab Navigation
// ============================================================================

const TabManager = {
    init() {
        const tabs = document.querySelectorAll('.nav-tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                switchTab(tab.dataset.tab);
            });
        });
    }
};

// ============================================================================
// File Upload Handling
// ============================================================================

const FileUpload = {
    file: null,
    maxSize: 500 * 1024 * 1024, // 500MB
    allowedTypes: ['csv', 'xlsx', 'xls', 'json', 'parquet'],

    init() {
        const dropZone = document.getElementById('drop-zone');
        const fileInput = document.getElementById('file-input');
        const uploadBtn = document.getElementById('upload-btn');
        const uploadArea = document.getElementById('upload-area');
        const removeBtn = document.getElementById('file-remove-btn');

        if (uploadArea) {
            uploadArea.addEventListener('click', () => {
                if (fileInput) fileInput.click();
            });

            uploadArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadArea.classList.add('drag-over');
            });

            uploadArea.addEventListener('dragleave', () => {
                uploadArea.classList.remove('drag-over');
            });

            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('drag-over');
                const files = e.dataTransfer.files;
                if (files.length > 0) {
                    this.handleFileSelect(files[0]);
                }
            });
        }

        if (fileInput) {
            fileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    this.handleFileSelect(e.target.files[0]);
                }
            });
        }

        if (uploadBtn) {
            uploadBtn.addEventListener('click', () => this.upload());
        }

        if (removeBtn) {
            removeBtn.addEventListener('click', () => this.removeFile());
        }
    },

    handleFileSelect(file) {
        const uploadArea = document.getElementById('upload-area');
        const fileInfo = document.getElementById('file-info');
        const fileName = document.getElementById('file-name');
        const fileSize = document.getElementById('file-size');
        const uploadBtn = document.getElementById('upload-btn');

        const extension = file.name.split('.').pop().toLowerCase();

        if (!this.allowedTypes.includes(extension)) {
            showNotification(`Invalid file type. Allowed types: ${this.allowedTypes.join(', ')}`, 'error');
            return;
        }

        if (file.size > this.maxSize) {
            showNotification('File size exceeds 500MB limit', 'error');
            return;
        }

        this.file = file;

        if (uploadArea) uploadArea.style.display = 'none';
        if (fileInfo) fileInfo.classList.add('visible');
        if (fileName) fileName.textContent = file.name;
        if (fileSize) fileSize.textContent = formatFileSize(file.size);
        if (uploadBtn) {
            uploadBtn.disabled = false;
            uploadBtn.innerHTML = `
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                    <polyline points="17 8 12 3 7 8"/>
                    <line x1="12" y1="3" x2="12" y2="15"/>
                </svg>
                Upload Dataset
            `;
        }

        showNotification('File selected successfully', 'success');
    },

    removeFile() {
        const uploadArea = document.getElementById('upload-area');
        const fileInfo = document.getElementById('file-info');
        const uploadBtn = document.getElementById('upload-btn');
        const fileInput = document.getElementById('file-input');
        const filePreview = document.getElementById('file-preview');

        this.file = null;

        if (uploadArea) uploadArea.style.display = 'block';
        if (fileInfo) fileInfo.classList.remove('visible');
        if (uploadBtn) {
            uploadBtn.disabled = true;
            uploadBtn.innerHTML = `
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                    <polyline points="17 8 12 3 7 8"/>
                    <line x1="12" y1="3" x2="12" y2="15"/>
                </svg>
                Upload Dataset
            `;
        }
        if (fileInput) fileInput.value = '';
        if (filePreview) filePreview.classList.remove('visible');

        showNotification('File removed', 'info');
    },

    async upload() {
        if (!this.file) {
            showNotification('Please select a file first', 'error');
            return;
        }

        const uploadBtn = document.getElementById('upload-btn');
        const uploadProgress = document.getElementById('upload-progress');
        const uploadPercent = document.getElementById('upload-percent');
        const uploadProgressBar = document.getElementById('upload-progress-bar');

        if (uploadBtn) {
            uploadBtn.disabled = true;
            uploadBtn.innerHTML = '<span class="loading-spinner"></span> Uploading...';
            uploadBtn.classList.add('uploading');
        }

        if (uploadProgress) uploadProgress.classList.add('visible');

        const formData = new FormData();
        formData.append('file', this.file);
        formData.append('session_id', AppState.currentSession || 'default');

        try {
            const response = await fetch('/api/upload', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`Upload failed: ${response.statusText}`);
            }

            const result = await response.json();

            if (result.success) {
                AppState.uploadedFile = result.file_path;
                AppState.currentSession = result.session_id;
                AppState.datasetColumns = [
                    ...(result.numeric_columns || []).map(c => ({ name: c, type: 'numeric' })),
                    ...(result.categorical_columns || []).map(c => ({ name: c, type: 'categorical' })),
                    ...(result.datetime_columns || []).map(c => ({ name: c, type: 'datetime' }))
                ];

                if (uploadBtn) {
                    uploadBtn.innerHTML = '✓ Upload Complete';
                    uploadBtn.classList.remove('uploading');
                    uploadBtn.classList.add('success');
                }

                this.showPreview(result);
                VisualizationManager.updateColumnSelects();

                // Initialize WebSocket connection
                WebSocketManager.connect(result.session_id);

                // Start analysis
                AnalysisManager.start(result.session_id);

                showNotification('File uploaded successfully!', 'success');
            } else {
                throw new Error(result.error || 'Upload failed');
            }
        } catch (error) {
            console.error('Upload error:', error);
            showNotification(`Upload failed: ${error.message}`, 'error');

            if (uploadBtn) {
                uploadBtn.disabled = false;
                uploadBtn.innerHTML = `
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                        <polyline points="17 8 12 3 7 8"/>
                        <line x1="12" y1="3" x2="12" y2="15"/>
                    </svg>
                    Upload Dataset
                `;
                uploadBtn.classList.remove('uploading');
                uploadBtn.classList.add('error');
            }
        }
    },

    showPreview(result) {
        const previewContainer = document.getElementById('file-preview');
        const previewRows = document.getElementById('preview-rows');
        const previewCols = document.getElementById('preview-cols');
        const previewMissing = document.getElementById('preview-missing');
        const previewDupes = document.getElementById('preview-dupes');
        const columnList = document.getElementById('column-list');

        if (previewRows) previewRows.textContent = result.rows?.toLocaleString() || '-';
        if (previewCols) previewCols.textContent = result.columns || '-';
        if (previewMissing) previewMissing.textContent = result.missing_values?.toLocaleString() || '-';
        if (previewDupes) previewDupes.textContent = result.duplicates?.toLocaleString() || '-';

        if (columnList) {
            const allColumns = [
                ...(result.numeric_columns || []),
                ...(result.categorical_columns || []),
                ...(result.datetime_columns || [])
            ];

            let html = '<h5>Columns</h5><div class="column-tags">';

            result.numeric_columns?.forEach(col => {
                html += `<span class="column-tag numeric">${col}</span>`;
            });
            result.categorical_columns?.forEach(col => {
                html += `<span class="column-tag categorical">${col}</span>`;
            });
            result.datetime_columns?.forEach(col => {
                html += `<span class="column-tag datetime">${col}</span>`;
            });

            html += '</div>';
            columnList.innerHTML = html;
        }

        if (previewContainer) previewContainer.classList.add('visible');
    }
};

// ============================================================================
// Chat Interface
// ============================================================================

const ChatInterface = {
    messages: [],

    init() {
        const chatInput = document.getElementById('chat-input');
        const sendBtn = document.getElementById('send-btn');
        const clearBtn = document.getElementById('clear-chat-btn');
        const exportBtn = document.getElementById('export-chat-btn');

        if (chatInput) {
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.send();
                }
            });

            // Auto-resize textarea
            chatInput.addEventListener('input', function() {
                this.style.height = 'auto';
                this.style.height = Math.min(this.scrollHeight, 120) + 'px';
            });
        }

        if (sendBtn) {
            sendBtn.addEventListener('click', () => this.send());
        }

        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clear());
        }

        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.export());
        }

        // Quick action buttons
        document.querySelectorAll('.quick-action, .quick-action-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const prompt = btn.dataset.prompt || btn.dataset.action;
                if (prompt) {
                    this.sendQuickAction(prompt);
                }
            });
        });
    },

    sendQuickAction(prompt) {
        const prompts = {
            'eda': 'Show me the exploratory data analysis results',
            'correlation': 'What are the key correlations in my data?',
            'ml': 'Explain the machine learning models that were trained',
            'dl': 'What deep learning models were used and their performance?'
        };

        const message = prompts[prompt] || prompt;

        if (AppState.currentSession) {
            this.send(message);
        } else {
            showNotification('Please upload a dataset first', 'warning');
        }
    },

    addMessage(role, content, metadata = {}) {
        const chatContainer = document.getElementById('chat-container');
        if (!chatContainer) return;

        // Remove welcome message if present
        const welcome = chatContainer.querySelector('.chat-welcome');
        if (welcome) welcome.remove();

        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${role}`;

        const timestamp = formatTime(new Date());

        messageDiv.innerHTML = `
            <div class="message-header">
                <span class="message-role">${role === 'user' ? 'You' : 'AI Assistant'}</span>
                <span class="message-time">${timestamp}</span>
            </div>
            <div class="message-content">${this.formatContent(content)}</div>
            ${metadata ? `<div class="message-metadata">${JSON.stringify(metadata, null, 2)}</div>` : ''}
        `;

        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;

        this.messages.push({ role, content, timestamp, metadata });
    },

    formatContent(content) {
        if (typeof content === 'string') {
            // Handle code blocks
            content = content.replace(/```(\w+)?\n([\s\S]*?)```/g, (match, lang, code) => {
                return `<pre><code class="language-${lang || 'text'}">${this.escapeHtml(code.trim())}</code></pre>`;
            });

            // Handle inline code
            content = content.replace(/`([^`]+)`/g, '<code>$1</code>');

            // Handle bold text
            content = content.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

            // Handle italic text
            content = content.replace(/\*([^*]+)\*/g, '<em>$1</em>');

            // Handle links
            content = content.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>');

            // Handle line breaks
            content = content.replace(/\n/g, '<br>');
        }
        return content;
    },

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },

    async send() {
        const chatInput = document.getElementById('chat-input');
        const sendBtn = document.getElementById('send-btn');

        if (!chatInput || !chatInput.value.trim()) return;

        const message = chatInput.value.trim();
        chatInput.value = '';
        chatInput.style.height = 'auto';

        this.addMessage('user', message);

        if (sendBtn) {
            sendBtn.disabled = true;
            sendBtn.innerHTML = '<span class="loading-spinner"></span>';
        }

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message,
                    session_id: AppState.currentSession,
                    history: this.messages
                })
            });

            if (!response.ok) {
                throw new Error(`Chat request failed: ${response.statusText}`);
            }

            const result = await response.json();

            if (result.success) {
                this.addMessage('assistant', result.response, result.metadata);
            } else {
                throw new Error(result.error || 'Chat request failed');
            }
        } catch (error) {
            console.error('Chat error:', error);
            this.addMessage('assistant', `Sorry, I encountered an error: ${error.message}`);
        } finally {
            if (sendBtn) {
                sendBtn.disabled = false;
                sendBtn.innerHTML = `
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <line x1="22" y1="2" x2="11" y2="13"/>
                        <polygon points="22 2 15 22 11 13 2 9 22 2"/>
                    </svg>
                `;
            }
        }
    },

    clear() {
        const chatContainer = document.getElementById('chat-container');
        if (chatContainer) {
            chatContainer.innerHTML = `
                <div class="chat-welcome">
                    <div class="welcome-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
                        </svg>
                    </div>
                    <h4>Welcome to AutoDS Assistant</h4>
                    <p>Upload a dataset and ask me questions about your data, analysis results, or data science concepts.</p>
                    <div class="quick-actions">
                        <button class="quick-action" data-prompt="What insights can you provide about my dataset?">What insights about my data?</button>
                        <button class="quick-action" data-prompt="Explain the machine learning models that were trained">Explain ML models</button>
                        <button class="quick-action" data-prompt="What are the key correlations in my data?">Key correlations</button>
                    </div>
                </div>
            `;
        }
        this.messages = [];
        showNotification('Chat cleared', 'info');

        // Re-attach quick action listeners
        document.querySelectorAll('.quick-action').forEach(btn => {
            btn.addEventListener('click', () => {
                const prompt = btn.dataset.prompt;
                if (prompt && AppState.currentSession) {
                    this.send(prompt);
                } else if (!AppState.currentSession) {
                    showNotification('Please upload a dataset first', 'warning');
                }
            });
        });
    },

    export() {
        const data = {
            messages: this.messages,
            exportDate: new Date().toISOString(),
            sessionId: AppState.currentSession
        };

        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `chat_export_${new Date().toISOString().split('T')[0]}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showNotification('Chat exported successfully', 'success');
    }
};

// ============================================================================
// Visualization Manager
// ============================================================================

const VisualizationManager = {
    chart: null,
    currentVizType: 'histogram',

    init() {
        const vizType = document.getElementById('viz-type');
        const vizColumn = document.getElementById('viz-column');
        const vizColumn2 = document.getElementById('viz-column2');
        const generateBtn = document.getElementById('generate-viz-btn');
        const downloadBtn = document.getElementById('download-viz-btn');

        if (vizType) {
            vizType.addEventListener('change', () => {
                this.currentVizType = vizType.value;
                this.toggleSecondColumn();
            });
        }

        if (generateBtn) {
            generateBtn.addEventListener('click', () => this.generate());
        }

        if (downloadBtn) {
            downloadBtn.addEventListener('click', () => this.download());
        }
    },

    toggleSecondColumn() {
        const vizColumn2 = document.getElementById('viz-column2');
        const requiresTwoColumns = ['scatter', 'correlation'];

        if (vizColumn2) {
            vizColumn2.style.display = requiresTwoColumns.includes(this.currentVizType) ? 'block' : 'none';
        }
    },

    updateColumnSelects() {
        const vizColumn = document.getElementById('viz-column');
        const vizColumn2 = document.getElementById('viz-column2');

        const numericColumns = AppState.datasetColumns
            .filter(c => c.type === 'numeric')
            .map(c => c.name);

        if (vizColumn) {
            vizColumn.innerHTML = '<option value="">Select Column</option>';
            numericColumns.forEach(col => {
                vizColumn.innerHTML += `<option value="${col}">${col}</option>`;
            });
        }

        if (vizColumn2) {
            vizColumn2.innerHTML = '<option value="">Select Second Column</option>';
            numericColumns.forEach(col => {
                vizColumn2.innerHTML += `<option value="${col}">${col}</option>`;
            });
        }
    },

    async generate() {
        if (!AppState.currentSession) {
            showNotification('Please upload a dataset first', 'warning');
            return;
        }

        const vizType = document.getElementById('viz-type')?.value;
        const column1 = document.getElementById('viz-column')?.value;
        const column2 = document.getElementById('viz-column2')?.value;
        const placeholder = document.getElementById('viz-placeholder');
        const chartContainer = document.getElementById('viz-chart');
        const downloadBtn = document.getElementById('download-viz-btn');

        if (!vizType || !column1) {
            showNotification('Please select visualization type and column', 'warning');
            return;
        }

        if (placeholder) placeholder.style.display = 'none';
        if (chartContainer) chartContainer.style.display = 'block';
        if (downloadBtn) downloadBtn.disabled = false;

        try {
            const response = await fetch('/api/visualize', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: AppState.currentSession,
                    viz_type: vizType,
                    column1: column1,
                    column2: column2
                })
            });

            if (!response.ok) {
                throw new Error(`Visualization request failed: ${response.statusText}`);
            }

            const result = await response.json();

            if (result.success) {
                this.renderChart(result);
                showNotification('Visualization generated', 'success');
            } else {
                throw new Error(result.error || 'Visualization failed');
            }
        } catch (error) {
            console.error('Visualization error:', error);
            showNotification(`Visualization failed: ${error.message}`, 'error');
        }
    },

    renderChart(data) {
        const canvas = document.getElementById('viz-canvas');
        const chartContainer = document.getElementById('viz-chart');

        if (!canvas || !chartContainer) return;

        if (this.chart) {
            this.chart.destroy();
        }

        const ctx = canvas.getContext('2d');

        const chartConfig = this.getChartConfig(data);
        this.chart = new Chart(ctx, chartConfig);

        chartContainer.classList.add('visible');
    },

    getChartConfig(data) {
        const config = {
            type: this.getChartType(),
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: data.label || 'Value',
                    data: data.values || [],
                    backgroundColor: this.getColors(data.values?.length || 10),
                    borderColor: this.getBorderColors(data.values?.length || 10),
                    borderWidth: 2,
                    fill: true,
                    tension: 0.3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        display: this.currentVizType === 'pie' || this.currentVizType === 'doughnut',
                        position: 'bottom'
                    },
                    tooltip: {
                        backgroundColor: 'rgba(30, 41, 59, 0.9)',
                        titleFont: { size: 14 },
                        bodyFont: { size: 13 },
                        padding: 12,
                        cornerRadius: 8
                    }
                },
                scales: this.currentVizType !== 'pie' && this.currentVizType !== 'doughnut' ? {
                    y: {
                        beginAtZero: true,
                        grid: { color: 'rgba(0, 0, 0, 0.05)' }
                    },
                    x: {
                        grid: { display: false }
                    }
                } : undefined,
                animation: {
                    duration: 750,
                    easing: 'easeOutQuart'
                }
            }
        };

        return config;
    },

    getChartType() {
        const typeMap = {
            'histogram': 'bar',
            'scatter': 'scatter',
            'correlation': 'bar',
            'boxplot': 'bar',
            'bar': 'bar',
            'line': 'line',
            'pie': 'pie',
            'doughnut': 'doughnut'
        };
        return typeMap[this.currentVizType] || 'bar';
    },

    getColors(count) {
        const colors = [
            'rgba(59, 130, 246, 0.6)',
            'rgba(16, 185, 129, 0.6)',
            'rgba(245, 158, 11, 0.6)',
            'rgba(239, 68, 68, 0.6)',
            'rgba(139, 92, 246, 0.6)',
            'rgba(236, 72, 153, 0.6)',
            'rgba(20, 184, 166, 0.6)',
            'rgba(249, 115, 22, 0.6)',
            'rgba(99, 102, 241, 0.6)',
            'rgba(163, 230, 53, 0.6)'
        ];
        return Array(count).fill(0).map((_, i) => colors[i % colors.length]);
    },

    getBorderColors(count) {
        const colors = [
            'rgb(59, 130, 246)',
            'rgb(16, 185, 129)',
            'rgb(245, 158, 11)',
            'rgb(239, 68, 68)',
            'rgb(139, 92, 246)',
            'rgb(236, 72, 153)',
            'rgb(20, 184, 166)',
            'rgb(249, 115, 22)',
            'rgb(99, 102, 241)',
            'rgb(163, 230, 53)'
        ];
        return Array(count).fill(0).map((_, i) => colors[i % colors.length]);
    },

    download() {
        const canvas = document.getElementById('viz-canvas');
        if (!canvas) return;

        const link = document.createElement('a');
        link.download = `visualization_${new Date().toISOString().split('T')[0]}.png`;
        link.href = canvas.toDataURL('image/png');
        link.click();

        showNotification('Chart downloaded', 'success');
    }
};

// ============================================================================
// WebSocket Manager
// ============================================================================

const WebSocketManager = {
    socket: null,
    reconnectAttempts: 0,
    maxReconnectAttempts: 5,
    reconnectDelay: 1000,

    connect(sessionId) {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/analysis/${sessionId}`;

        this.socket = new WebSocket(wsUrl);

        this.socket.onopen = () => {
            console.log('WebSocket connected');
            AppState.isConnected = true;
            this.reconnectAttempts = 0;
            showNotification('Connected to analysis stream', 'success');
        };

        this.socket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            } catch (error) {
                console.error('WebSocket message parse error:', error);
            }
        };

        this.socket.onclose = (event) => {
            console.log('WebSocket closed:', event.code, event.reason);
            AppState.isConnected = false;

            if (event.code !== 1000) {
                this.attemptReconnect(sessionId);
            }
        };

        this.socket.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    },

    handleMessage(data) {
        switch (data.type) {
            case 'progress':
                AnalysisManager.updateProgress(data.progress, data.message);
                AnalysisManager.addLog(data.message, 'info');
                break;

            case 'log':
                AnalysisManager.addLog(data.message, data.level || 'info');
                break;

            case 'status':
                AnalysisManager.updateStatus(data.status, data.details);
                break;

            case 'result':
                AnalysisManager.handleResult(data);
                break;

            case 'error':
                showNotification(data.message, 'error');
                AnalysisManager.addLog(data.message, 'error');
                break;

            case 'complete':
                AnalysisManager.complete(data);
                break;

            default:
                console.log('Unknown message type:', data.type);
        }
    },

    send(data) {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify(data));
        }
    },

    attemptReconnect(sessionId) {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            showNotification('Unable to reconnect to analysis stream', 'error');
            return;
        }

        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);

        showNotification(`Reconnecting in ${delay / 1000}s... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`, 'info');

        setTimeout(() => {
            this.connect(sessionId);
        }, delay);
    },

    disconnect() {
        if (this.socket) {
            this.socket.close(1000, 'Client disconnect');
            this.socket = null;
        }
    }
};

// ============================================================================
// Analysis Manager
// ============================================================================

const AnalysisManager = {
    status: 'idle',
    logs: [],

    init() {
        const abortBtn = document.getElementById('abort-btn');
        if (abortBtn) {
            abortBtn.addEventListener('click', () => this.abort());
        }

        const clearLogBtn = document.getElementById('clear-log-btn');
        if (clearLogBtn) {
            clearLogBtn.addEventListener('click', () => this.clearLogs());
        }
    },

    clearLogs() {
        const logContainer = document.getElementById('analysis-logs');
        if (logContainer) {
            logContainer.innerHTML = `
                <div class="log-entry">
                    <span class="log-time">--:--:--</span>
                    <span class="log-level info">[INFO]</span>
                    <span class="log-message">Logs cleared</span>
                </div>
            `;
        }
        this.logs = [];
    },

    async start(sessionId) {
        switchTab('analysis');
        this.updateProgress(0, 'Starting analysis...');
        this.addLog('Initializing analysis pipeline...', 'info');

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId,
                    file_path: AppState.uploadedFile
                })
            });

            if (!response.ok) {
                throw new Error(`Analysis request failed: ${response.statusText}`);
            }

            const result = await response.json();

            if (result.success) {
                this.status = 'running';
                this.updateStatus('running', 'Analysis pipeline initialized');
                showNotification('Analysis started successfully', 'success');
            } else {
                throw new Error(result.error || 'Analysis request failed');
            }
        } catch (error) {
            console.error('Analysis start error:', error);
            showNotification(`Failed to start analysis: ${error.message}`, 'error');
            this.addLog(`Failed to start analysis: ${error.message}`, 'error');
        }
    },

    updateProgress(percent, message = '') {
        const progressBar = document.getElementById('progress-bar');
        const progressText = document.getElementById('progress-text');
        const progressMessage = document.getElementById('progress-message');

        if (progressBar) {
            progressBar.style.width = `${percent}%`;
        }
        if (progressText) {
            progressText.textContent = `${percent}%`;
        }
        if (progressMessage && message) {
            progressMessage.textContent = message;
        }
        AppState.analysisProgress = percent;
    },

    addLog(message, level = 'info') {
        const logContainer = document.getElementById('analysis-logs');
        if (!logContainer) return;

        const logEntry = document.createElement('div');
        logEntry.className = `log-entry log-${level}`;
        const timestamp = formatTime(new Date());

        logEntry.innerHTML = `
            <span class="log-time">${timestamp}</span>
            <span class="log-level ${level}">[${level.toUpperCase()}]</span>
            <span class="log-message">${message}</span>
        `;

        logContainer.appendChild(logEntry);
        logContainer.scrollTop = logContainer.scrollHeight;

        this.logs.push({ message, level, timestamp });
    },

    updateStatus(status, details) {
        this.status = status;
        const statusElement = document.getElementById('analysis-status');
        const detailsElement = document.getElementById('analysis-details');
        const abortBtn = document.getElementById('abort-btn');

        if (statusElement) {
            statusElement.textContent = status.charAt(0).toUpperCase() + status.slice(1);
            statusElement.className = `status-badge status-${status}`;
        }

        if (detailsElement) {
            detailsElement.textContent = details;
        }

        if (abortBtn) {
            abortBtn.disabled = status !== 'running';
        }
    },

    handleResult(data) {
        this.addLog(`Received result: ${data.category}`, 'info');

        // Update analysis card status
        this.updateCardStatus(data.category, 'completed');

        // Store results for display
        if (!AppState.analysisResults) {
            AppState.analysisResults = {};
        }
        AppState.analysisResults[data.category] = data.result;

        // Update UI based on result type
        switch (data.category) {
            case 'eda':
                this.displayEDA(data.result);
                break;
            case 'correlation':
                this.displayCorrelation(data.result);
                break;
            case 'ml_models':
                this.displayMLModels(data.result);
                break;
            case 'dl_models':
                this.displayDLModels(data.result);
                break;
        }
    },

    updateCardStatus(category, status) {
        const cardMap = {
            'eda': 'eda-card',
            'correlation': 'correlation-card',
            'ml_models': 'ml-card',
            'dl_models': 'dl-card'
        };

        const cardId = cardMap[category];
        if (!cardId) return;

        const card = document.getElementById(cardId);
        if (card) {
            const statusEl = card.querySelector('.card-status');
            if (statusEl) {
                statusEl.textContent = status;
                statusEl.className = `card-status status-${status}`;
            }
        }
    },

    displayEDA(result) {
        const container = document.getElementById('eda-results');
        if (!container) return;

        container.innerHTML = `
            <div class="result-content">
                <div class="preview-stats">
                    <div class="stat-item">
                        <span class="stat-label">Rows</span>
                        <span class="stat-value">${result.shape[0].toLocaleString()}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Columns</span>
                        <span class="stat-value">${result.shape[1]}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Missing</span>
                        <span class="stat-value">${result.missing_values.toLocaleString()}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Duplicates</span>
                        <span class="stat-value">${result.duplicates.toLocaleString()}</span>
                    </div>
                </div>
                <div class="column-list">
                    <h5>Column Types</h5>
                    <div class="column-tags">
                        ${result.numeric_columns?.map(c => `<span class="column-tag numeric">${c}</span>`).join('') || ''}
                        ${result.categorical_columns?.map(c => `<span class="column-tag categorical">${c}</span>`).join('') || ''}
                        ${result.datetime_columns?.map(c => `<span class="column-tag datetime">${c}</span>`).join('') || ''}
                    </div>
                </div>
            </div>
        `;
        container.style.display = 'block';
    },

    displayCorrelation(result) {
        const container = document.getElementById('correlation-results');
        if (!container) return;

        container.innerHTML = `
            <div class="result-content">
                <h4 style="margin-bottom: 16px; font-size: 1rem; font-weight: 600;">Top Positive Correlations</h4>
                <ul style="margin-bottom: 16px; padding-left: 20px;">
                    ${result.top_positive?.map(c => `<li>${c[0]} ↔ ${c[1]}: ${c[2].toFixed(3)}</li>`).join('') || '<li>None found</li>'}
                </ul>
                <h4 style="margin-bottom: 16px; font-size: 1rem; font-weight: 600;">Top Negative Correlations</h4>
                <ul style="padding-left: 20px;">
                    ${result.top_negative?.map(c => `<li>${c[0]} ↔ ${c[1]}: ${c[2].toFixed(3)}</li>`).join('') || '<li>None found</li>'}
                </ul>
            </div>
        `;
        container.style.display = 'block';
    },

    displayMLModels(result) {
        const container = document.getElementById('ml-results');
        if (!container) return;

        let modelsHtml = '';
        for (const [modelName, modelResult] of Object.entries(result)) {
            modelsHtml += `
                <div class="analysis-card" style="margin-top: 16px;">
                    <div class="card-header">
                        <h3>${modelResult.model_type || modelName}</h3>
                        <span class="card-status status-${modelResult.status}">${modelResult.status}</span>
                    </div>
                    ${modelResult.metrics ? `
                        <div class="preview-stats" style="margin-top: 12px;">
                            ${Object.entries(modelResult.metrics).map(([k, v]) => `
                                <div class="stat-item">
                                    <span class="stat-label">${k}</span>
                                    <span class="stat-value">${typeof v === 'number' ? v.toFixed(4) : v}</span>
                                </div>
                            `).join('')}
                        </div>
                    ` : ''}
                </div>
            `;
        }

        container.innerHTML = `
            <div class="result-content">
                ${modelsHtml || '<p>No models were evaluated.</p>'}
            </div>
        `;
        container.style.display = 'block';
    },

    displayDLModels(result) {
        const container = document.getElementById('dl-results');
        if (!container) return;

        let modelsHtml = '';
        for (const [modelName, modelResult] of Object.entries(result)) {
            modelsHtml += `
                <div class="analysis-card" style="margin-top: 16px;">
                    <div class="card-header">
                        <h3>${modelResult.model_type || modelName}</h3>
                        <span class="card-status status-${modelResult.status}">${modelResult.status}</span>
                    </div>
                    ${modelResult.metrics ? `
                        <div class="preview-stats" style="margin-top: 12px;">
                            ${Object.entries(modelResult.metrics).map(([k, v]) => `
                                <div class="stat-item">
                                    <span class="stat-label">${k}</span>
                                    <span class="stat-value">${typeof v === 'number' ? v.toFixed(4) : v}</span>
                                </div>
                            `).join('')}
                        </div>
                    ` : ''}
                </div>
            `;
        }

        container.innerHTML = `
            <div class="result-content">
                ${modelsHtml || '<p>No deep learning models were evaluated.</p>'}
            </div>
        `;
        container.style.display = 'block';
    },

    complete(data) {
        this.status = 'completed';
        this.updateProgress(100, 'Analysis complete!');
        this.updateStatus('completed', 'All analysis tasks finished successfully');
        this.addLog('Analysis completed successfully!', 'success');

        showNotification('Analysis complete!', 'success');

        // Update all pending cards to completed
        ['eda-card', 'correlation-card', 'ml-card', 'dl-card'].forEach(cardId => {
            this.updateCardStatus(cardId.replace('-card', ''), 'completed');
        });

        // Display summary
        if (data.summary) {
            this.displaySummary(data.summary);
        }

        // Switch to visualization tab after analysis
        setTimeout(() => {
            showNotification('You can now view visualizations', 'info');
        }, 2000);
    },

    displaySummary(summary) {
        const container = document.getElementById('analysis-summary');
        if (!container) return;

        container.innerHTML = `
            <div class="summary-content">
                <div class="preview-stats">
                    <div class="stat-item">
                        <span class="stat-label">Total Models</span>
                        <span class="stat-value">${summary.total_models || 'N/A'}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Best Model</span>
                        <span class="stat-value">${summary.best_model || 'N/A'}</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-label">Best Metric</span>
                        <span class="stat-value">${summary.best_metric || 'N/A'}</span>
                    </div>
                </div>
                ${summary.insights ? `
                    <div style="margin-top: 16px;">
                        <h4 style="font-size: 1rem; font-weight: 600; margin-bottom: 12px;">Key Insights</h4>
                        <ul style="padding-left: 20px;">
                            ${summary.insights.map(i => `<li>${i}</li>`).join('')}
                        </ul>
                    </div>
                ` : ''}
            </div>
        `;
        container.style.display = 'block';
    },

    abort() {
        if (this.status !== 'running') return;

        fetch('/api/analyze/abort', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: AppState.currentSession })
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                this.status = 'aborted';
                this.updateStatus('aborted', 'Analysis was aborted by user');
                this.addLog('Analysis aborted by user', 'warning');
                showNotification('Analysis aborted', 'info');
            }
        })
        .catch(error => {
            console.error('Abort error:', error);
            showNotification('Failed to abort analysis', 'error');
        });
    }
};

// ============================================================================
// Results Manager
// ============================================================================

const ResultsManager = {
    init() {
        const newAnalysisBtn = document.getElementById('new-analysis-btn');

        if (newAnalysisBtn) {
            newAnalysisBtn.addEventListener('click', () => this.newAnalysis());
        }
    },

    newAnalysis() {
        // Reset state
        AppState.currentSession = null;
        AppState.uploadedFile = null;
        AppState.analysisResults = null;
        AppState.datasetColumns = [];
        AnalysisManager.logs = [];
        AnalysisManager.status = 'idle';

        // Reset UI
        FileUpload.removeFile();
        AnalysisManager.clearLogs();
        switchTab('upload');

        // Reset progress
        AnalysisManager.updateProgress(0, 'Upload a dataset to begin analysis');
        AnalysisManager.updateStatus('idle', 'Ready for analysis');

        // Reset analysis cards
        ['eda-card', 'correlation-card', 'ml-card', 'dl-card'].forEach(cardId => {
            const card = document.getElementById(cardId);
            if (card) {
                const statusEl = card.querySelector('.card-status');
                if (statusEl) {
                    statusEl.textContent = 'Pending';
                    statusEl.className = 'card-status status-pending';
                }
            }
        });

        // Hide result sections
        ['eda-results', 'correlation-results', 'ml-results', 'dl-results', 'analysis-summary'].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.style.display = 'none';
        });

        // Disconnect WebSocket
        WebSocketManager.disconnect();

        showNotification('Ready for new analysis', 'info');
    }
};

// ============================================================================
// Initialization
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('Initializing AutoDS Platform...');

    // Initialize all components
    TabManager.init();
    FileUpload.init();
    ChatInterface.init();
    AnalysisManager.init();
    VisualizationManager.init();
    ResultsManager.init();

    // Add initial chat message
    ChatInterface.addMessage('assistant', 'Hello! I\'m your data analysis assistant. Upload a dataset to begin, or ask me questions about data analysis.');

    // Check for saved session
    const savedSession = localStorage.getItem('currentSession');
    if (savedSession) {
        AppState.currentSession = savedSession;
        console.log('Restored session:', savedSession);
    }

    console.log('AutoDS Platform initialized successfully');
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    WebSocketManager.disconnect();
});
