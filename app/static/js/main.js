/**
 * Main Application JavaScript
 * Handles file uploads, chat interactions, and WebSocket communications
 * for the Data Science Analysis Platform
 */

// ============================================================================
// Application State Management
// ============================================================================

const AppState = {
    currentStep: 'upload',
    isConnected: false,
    currentSession: null,
    analysisProgress: 0,
    uploadedFile: null,
    chatHistory: [],
    websocket: null
};

// ============================================================================
// Utility Functions
// ============================================================================

/**
 * Shows a specific step in the application
 */
function showStep(stepName) {
    const steps = ['upload', 'analysis', 'results'];
    steps.forEach(step => {
        const element = document.getElementById(`${step}-section`);
        if (element) {
            element.classList.remove('active');
            if (step === stepName) {
                element.classList.add('active');
            }
        }
    });
    AppState.currentStep = stepName;
}

/**
 * Updates the progress bar
 */
function updateProgress(percent, message = '') {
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
}

/**
 * Shows a notification to the user
 */
function showNotification(message, type = 'info') {
    const container = document.getElementById('notification-container');
    if (!container) return;
    
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <span class="notification-icon">
            ${type === 'success' ? '✓' : type === 'error' ? '✗' : 'ℹ'}
        </span>
        <span class="notification-message">${message}</span>
    `;
    
    container.appendChild(notification);
    
    setTimeout(() => {
        notification.classList.add('fade-out');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

/**
 * Formats a timestamp for display
 */
function formatTime(date) {
    return new Intl.DateTimeFormat('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    }).format(date);
}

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
        
        if (dropZone) {
            dropZone.addEventListener('dragover', (e) => {
                e.preventDefault();
                dropZone.classList.add('drag-over');
            });
            
            dropZone.addEventListener('dragleave', () => {
                dropZone.classList.remove('drag-over');
            });
            
            dropZone.addEventListener('drop', (e) => {
                e.preventDefault();
                dropZone.classList.remove('drag-over');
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
    },
    
    handleFileSelect(file) {
        const fileInfo = document.getElementById('file-info');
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
        
        if (fileInfo) {
            fileInfo.innerHTML = `
                <div class="file-item">
                    <span class="file-icon">📄</span>
                    <span class="file-name">${file.name}</span>
                    <span class="file-size">${this.formatSize(file.size)}</span>
                </div>
            `;
            fileInfo.classList.add('visible');
        }
        
        if (uploadBtn) {
            uploadBtn.disabled = false;
            uploadBtn.classList.add('ready');
        }
    },
    
    formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    },
    
    async upload() {
        if (!this.file) {
            showNotification('Please select a file first', 'error');
            return;
        }
        
        const uploadBtn = document.getElementById('upload-btn');
        const uploadProgress = document.getElementById('upload-progress');
        
        if (uploadBtn) {
            uploadBtn.disabled = true;
            uploadBtn.innerHTML = '<span class="loading-spinner"></span> Uploading...';
        }
        
        if (uploadProgress) {
            uploadProgress.classList.add('visible');
        }
        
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
                
                showNotification('File uploaded successfully!', 'success');
                this.showPreview(result);
                
                // Initialize WebSocket connection
                WebSocketManager.connect(result.session_id);
                
                // Start analysis
                AnalysisManager.start(result.session_id);
            } else {
                throw new Error(result.error || 'Upload failed');
            }
        } catch (error) {
            console.error('Upload error:', error);
            showNotification(`Upload failed: ${error.message}`, 'error');
            
            if (uploadBtn) {
                uploadBtn.disabled = false;
                uploadBtn.innerHTML = 'Upload File';
            }
        }
    },
    
    showPreview(result) {
        const previewContainer = document.getElementById('file-preview');
        if (!previewContainer) return;
        
        previewContainer.innerHTML = `
            <div class="preview-card">
                <h4>Data Preview</h4>
                <p><strong>Rows:</strong> ${result.rows.toLocaleString()}</p>
                <p><strong>Columns:</strong> ${result.columns}</p>
                <p><strong>Missing Values:</strong> ${result.missing_values.toLocaleString()}</p>
                <p><strong>Numeric Columns:</strong> ${result.numeric_columns.join(', ') || 'None'}</p>
                <p><strong>Categorical Columns:</strong> ${result.categorical_columns.join(', ') || 'None'}</p>
            </div>
        `;
        previewContainer.classList.add('visible');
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
        
        if (chatInput) {
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    this.send();
                }
            });
        }
        
        if (sendBtn) {
            sendBtn.addEventListener('click', () => this.send());
        }
        
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clear());
        }
    },
    
    addMessage(role, content, metadata = {}) {
        const chatContainer = document.getElementById('chat-container');
        if (!chatContainer) return;
        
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
                sendBtn.innerHTML = 'Send';
            }
        }
    },
    
    clear() {
        const chatContainer = document.getElementById('chat-container');
        if (chatContainer) {
            chatContainer.innerHTML = '';
        }
        this.messages = [];
        this.addMessage('assistant', 'Hello! I\'m your data analysis assistant. You can ask me questions about your uploaded dataset, analysis results, or any data-related queries. How can I help you today?');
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
                updateProgress(data.progress, data.message);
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
    },
    
    async start(sessionId) {
        showStep('analysis');
        updateProgress(0, 'Starting analysis...');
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
    
    addLog(message, level = 'info') {
        const logContainer = document.getElementById('analysis-logs');
        if (!logContainer) return;
        
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry log-${level}`;
        const timestamp = formatTime(new Date());
        
        logEntry.innerHTML = `
            <span class="log-time">${timestamp}</span>
            <span class="log-level">[${level.toUpperCase()}]</span>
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
        
        if (statusElement) {
            statusElement.textContent = status.charAt(0).toUpperCase() + status.slice(1);
            statusElement.className = `status-badge status-${status}`;
        }
        
        if (detailsElement) {
            detailsElement.textContent = details;
        }
    },
    
    handleResult(data) {
        this.addLog(`Received result: ${data.category}`, 'info');
        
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
    
    displayEDA(result) {
        const container = document.getElementById('eda-results');
        if (!container) return;
        
        container.innerHTML = `
            <div class="result-card">
                <h4>Exploratory Data Analysis</h4>
                <div class="result-content">
                    <p><strong>Dataset Shape:</strong> ${result.shape[0]} rows × ${result.shape[1]} columns</p>
                    <p><strong>Missing Values:</strong> ${result.missing_values}</p>
                    <p><strong>Duplicate Rows:</strong> ${result.duplicates}</p>
                    <h5>Column Types:</h5>
                    <ul>
                        <li>Numeric: ${result.numeric_columns.join(', ') || 'None'}</li>
                        <li>Categorical: ${result.categorical_columns.join(', ') || 'None'}</li>
                        <li>Datetime: ${result.datetime_columns.join(', ') || 'None'}</li>
                    </ul>
                    ${result.statistics ? `
                        <h5>Summary Statistics:</h5>
                        <pre>${JSON.stringify(result.statistics, null, 2)}</pre>
                    ` : ''}
                </div>
            </div>
        `;
        container.classList.add('visible');
    },
    
    displayCorrelation(result) {
        const container = document.getElementById('correlation-results');
        if (!container) return;
        
        container.innerHTML = `
            <div class="result-card">
                <h4>Correlation Analysis</h4>
                <div class="result-content">
                    <p><strong>Top Positive Correlations:</strong></p>
                    <ul>
                        ${result.top_positive ? result.top_positive.map(c => 
                            `<li>${c[0]} ↔ ${c[1]}: ${c[2].toFixed(3)}</li>`
                        ).join('') : '<li>None found</li>'}
                    </ul>
                    <p><strong>Top Negative Correlations:</strong></p>
                    <ul>
                        ${result.top_negative ? result.top_negative.map(c => 
                            `<li>${c[0]} ↔ ${c[1]}: ${c[2].toFixed(3)}</li>`
                        ).join('') : '<li>None found</li>'}
                    </ul>
                    ${result.correlation_matrix ? `
                        <h5>Correlation Matrix:</h5>
                        <pre>${JSON.stringify(result.correlation_matrix, null, 2)}</pre>
                    ` : ''}
                </div>
            </div>
        `;
        container.classList.add('visible');
    },
    
    displayMLModels(result) {
        const container = document.getElementById('ml-results');
        if (!container) return;
        
        let modelsHtml = '';
        for (const [modelName, modelResult] of Object.entries(result)) {
            modelsHtml += `
                <div class="model-card">
                    <h5>${modelResult.model_type || modelName}</h5>
                    <p><strong>Status:</strong> <span class="status-${modelResult.status}">${modelResult.status}</span></p>
                    ${modelResult.metrics ? `
                        <h6>Metrics:</h6>
                        <ul>
                            ${Object.entries(modelResult.metrics).map(([k, v]) => 
                                `<li>${k}: ${typeof v === 'number' ? v.toFixed(4) : v}</li>`
                            ).join('')}
                        </ul>
                    ` : ''}
                    ${modelResult.feature_importance ? `
                        <h6>Feature Importance:</h6>
                        <pre>${JSON.stringify(modelResult.feature_importance, null, 2)}</pre>
                    ` : ''}
                    ${modelResult.error ? `<p class="error-text">Error: ${modelResult.error}</p>` : ''}
                </div>
            `;
        }
        
        container.innerHTML = `
            <div class="result-card">
                <h4>Machine Learning Models</h4>
                <div class="result-content">
                    ${modelsHtml || '<p>No models were evaluated.</p>'}
                </div>
            </div>
        `;
        container.classList.add('visible');
    },
    
    displayDLModels(result) {
        const container = document.getElementById('dl-results');
        if (!container) return;
        
        let modelsHtml = '';
        for (const [modelName, modelResult] of Object.entries(result)) {
            modelsHtml += `
                <div class="model-card">
                    <h5>${modelResult.model_type || modelName}</h5>
                    <p><strong>Status:</strong> <span class="status-${modelResult.status}">${modelResult.status}</span></p>
                    ${modelResult.metrics ? `
                        <h6>Metrics:</h6>
                        <ul>
                            ${Object.entries(modelResult.metrics).map(([k, v]) => 
                                `<li>${k}: ${typeof v === 'number' ? v.toFixed(4) : v}</li>`
                            ).join('')}
                        </ul>
                    ` : ''}
                    ${modelResult.architecture ? `
                        <h6>Architecture:</h6>
                        <pre>${JSON.stringify(modelResult.architecture, null, 2)}</pre>
                    ` : ''}
                    ${modelResult.error ? `<p class="error-text">Error: ${modelResult.error}</p>` : ''}
                </div>
            `;
        }
        
        container.innerHTML = `
            <div class="result-card">
                <h4>Deep Learning Models</h4>
                <div class="result-content">
                    ${modelsHtml || '<p>No deep learning models were evaluated.</p>'}
                </div>
            </div>
        `;
        container.classList.add('visible');
    },
    
    complete(data) {
        this.status = 'completed';
        updateProgress(100, 'Analysis complete!');
        this.updateStatus('completed', 'All analysis tasks finished successfully');
        this.addLog('Analysis completed successfully!', 'success');
        
        showNotification('Analysis complete!', 'success');
        showStep('results');
        
        // Display all collected results
        if (data.summary) {
            this.displaySummary(data.summary);
        }
    },
    
    displaySummary(summary) {
        const container = document.getElementById('analysis-summary');
        if (!container) return;
        
        container.innerHTML = `
            <div class="summary-card">
                <h4>Analysis Summary</h4>
                <div class="summary-content">
                    <p><strong>Total Models Evaluated:</strong> ${summary.total_models || 'N/A'}</p>
                    <p><strong>Best Model:</strong> ${summary.best_model || 'N/A'}</p>
                    <p><strong>Best Metric:</strong> ${summary.best_metric || 'N/A'}</p>
                    <p><strong>Key Insights:</strong></p>
                    <ul>
                        ${summary.insights ? summary.insights.map(i => `<li>${i}</li>`).join('') : '<li>No insights generated</li>'}
                    </ul>
                </div>
            </div>
        `;
        container.classList.add('visible');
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
        const exportBtn = document.getElementById('export-results-btn');
        const newAnalysisBtn = document.getElementById('new-analysis-btn');
        
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.export());
        }
        
        if (newAnalysisBtn) {
            newAnalysisBtn.addEventListener('click', () => this.newAnalysis());
        }
    },
    
    export() {
        const results = {
            session_id: AppState.currentSession,
            file: AppState.uploadedFile,
            analysis_results: AppState.analysisResults,
            logs: AnalysisManager.logs,
            timestamp: new Date().toISOString()
        };
        
        const blob = new Blob([JSON.stringify(results, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `analysis_results_${AppState.currentSession}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        showNotification('Results exported successfully', 'success');
    },
    
    newAnalysis() {
        // Reset state
        AppState.currentSession = null;
        AppState.uploadedFile = null;
        AppState.analysisResults = null;
        AnalysisManager.logs = [];
        AnalysisManager.status = 'idle';
        
        // Clear UI
        const fileInfo = document.getElementById('file-info');
        const filePreview = document.getElementById('file-preview');
        const uploadProgress = document.getElementById('upload-progress');
        const analysisLogs = document.getElementById('analysis-logs');
        const resultSections = document.querySelectorAll('.result-card-container');
        
        if (fileInfo) fileInfo.classList.remove('visible');
        if (filePreview) filePreview.classList.remove('visible');
        if (uploadProgress) uploadProgress.classList.remove('visible');
        if (analysisLogs) analysisLogs.innerHTML = '';
        
        resultSections.forEach(section => {
            section.classList.remove('visible');
            const content = section.querySelector('.result-content, .result-card');
            if (content) content.innerHTML = '';
        });
        
        // Reset progress
        updateProgress(0, '');
        
        // Disconnect WebSocket
        WebSocketManager.disconnect();
        
        // Go back to upload
        showStep('upload');
        showNotification('Ready for new analysis', 'info');
    }
};

// ============================================================================
// Initialization
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('Initializing application...');
    
    // Initialize all components
    FileUpload.init();
    ChatInterface.init();
    AnalysisManager.init();
    ResultsManager.init();
    
    // Add initial chat message
    ChatInterface.addMessage('assistant', 'Hello! I\'m your data analysis assistant. Upload a dataset to begin, or ask me questions about data analysis.');
    
    // Check for saved session
    const savedSession = localStorage.getItem('currentSession');
    if (savedSession) {
        AppState.currentSession = savedSession;
        console.log('Restored session:', savedSession);
    }
    
    console.log('Application initialized successfully');
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    WebSocketManager.disconnect();
});
