/**
 * Main Application - DigiSF AutoDS Frontend
 * Orchestrates all modules and handles navigation
 */

const App = {
    currentView: 'chat',
    currentDataset: null,
    sessionId: null,
    
    /**
     * Initialize application
     */
    init() {
        console.log('Initializing DigiSF AutoDS...');
        
        // Initialize modules
        Chat.init();
        Upload.init();
        
        // Setup navigation
        this.setupNavigation();
        
        // Setup session
        this.setupSession();
        
        // Setup WebSocket connection
        this.setupWebSocket();
        
        // Load initial data
        this.loadDatasets();
        
        console.log('Application initialized successfully');
    },
    
    /**
     * Setup navigation
     */
    setupNavigation() {
        const navItems = document.querySelectorAll('.nav-item');
        const views = document.querySelectorAll('.view');
        
        navItems.forEach(item => {
            item.addEventListener('click', () => {
                const view = item.dataset.view;
                this.showView(view);
                
                // Update active nav
                navItems.forEach(nav => nav.classList.remove('active'));
                item.classList.add('active');
            });
        });
        
        // New session button
        const newSessionBtn = document.getElementById('new-session-btn');
        if (newSessionBtn) {
            newSessionBtn.addEventListener('click', () => this.newSession());
        }
    },
    
    /**
     * Switch to a different view
     */
    showView(viewName) {
        const views = document.querySelectorAll('.view');
        const pageTitle = document.getElementById('page-title');
        const pageSubtitle = document.getElementById('page-subtitle');
        
        const viewConfig = {
            chat: { title: 'Data Science Assistant', subtitle: 'Chat with your data and get intelligent insights' },
            upload: { title: 'Upload Data', subtitle: 'Add datasets for analysis' },
            datasets: { title: 'Your Datasets', subtitle: 'Browse and manage your data' },
            analysis: { title: 'Analysis Results', subtitle: 'View analysis outputs and model results' },
            logs: { title: 'AI Interaction Logs', subtitle: 'Track agent decisions and reasoning' },
        };
        
        const config = viewConfig[viewName] || { title: 'DigiSF AutoDS', subtitle: '' };
        
        if (pageTitle) pageTitle.textContent = config.title;
        if (pageSubtitle) pageSubtitle.textContent = config.subtitle;
        
        views.forEach(view => view.classList.remove('active'));
        const targetView = document.getElementById(`${viewName}-view`);
        if (targetView) targetView.classList.add('active');
        
        this.currentView = viewName;
        
        // Load view-specific data
        if (viewName === 'datasets') {
            this.loadDatasets();
        } else if (viewName === 'analysis') {
            this.loadAnalysisResults();
        }
    },
    
    /**
     * Setup session management
     */
    setupSession() {
        // Try to restore previous session
        const savedSession = localStorage.getItem('currentSession');
        if (savedSession) {
            this.sessionId = savedSession;
            document.getElementById('current-session').textContent = this.sessionId.substring(0, 8);
        } else {
            this.newSession();
        }
    },
    
    /**
     * Create new session
     */
    newSession() {
        this.sessionId = this.generateId();
        localStorage.setItem('currentSession', this.sessionId);
        document.getElementById('current-session').textContent = this.sessionId.substring(0, 8);
        
        // Clear chat
        Chat.clear();
        Chat.addSystemMessage('New session started. How can I help you with your data?');
        
        // Reset dataset
        this.currentDataset = null;
        this.updateDatasetInfo(null);
        
        console.log('New session:', this.sessionId);
    },
    
    /**
     * Setup WebSocket connection
     */
    setupWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/terminal`;
        
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.updateStatus('online');
        };
        
        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.handleWebSocketMessage(data);
            } catch (e) {
                console.error('WebSocket message parse error:', e);
            }
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            this.updateStatus('offline');
            // Attempt reconnect after 5 seconds
            setTimeout(() => this.setupWebSocket(), 5000);
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    },
    
    /**
     * Handle WebSocket message
     */
    handleWebSocketMessage(data) {
        if (data.type === 'output') {
            if (data.stream === 'stdout') {
                // Display terminal output
                console.log('[Terminal]', data.content);
            } else if (data.stream === 'system' && data.content === 'COMMAND_COMPLETE') {
                // Command completed
                console.log('Command completed');
            }
        } else if (data.type === 'heartbeat') {
            // Respond to heartbeat
            this.ws.send(JSON.stringify({ type: 'heartbeat' }));
        }
    },
    
    /**
     * Load datasets
     */
    async loadDatasets() {
        try {
            const result = await Api.get('/datasets');
            this.renderDatasets(result.datasets || []);
        } catch (error) {
            console.error('Failed to load datasets:', error);
        }
    },
    
    /**
     * Render datasets grid
     */
    renderDatasets(datasets) {
        const grid = document.getElementById('datasets-grid');
        if (!grid) return;
        
        if (datasets.length === 0) {
            grid.innerHTML = `
                <div class="no-datasets">
                    <p>No datasets found. Upload a dataset to get started.</p>
                </div>
            `;
            return;
        }
        
        grid.innerHTML = datasets.map(ds => `
            <div class="dataset-tile" data-path="${ds.path}">
                <div class="dataset-tile-header">
                    <span class="dataset-tile-icon">📊</span>
                    <div class="dataset-tile-actions">
                        <button class="btn btn-small" onclick="App.loadDataset('${ds.path}')">Load</button>
                        <button class="btn btn-small btn-danger" onclick="App.deleteDataset('${ds.path}')">×</button>
                    </div>
                </div>
                <div class="dataset-tile-title">${ds.name}</div>
                <div class="dataset-tile-meta">
                    ${this.formatSize(ds.size)}
                </div>
            </div>
        `).join('');
    },
    
    /**
     * Load a dataset
     */
    async loadDataset(path) {
        this.currentDataset = path;
        
        try {
            // Get dataset info
            const response = await fetch(path);
            const blob = await response.blob();
            
            const info = {
                name: path.split('/').pop(),
                path: path,
                size: blob.size,
                rows: 'Loading...',
                columns: 'Loading...',
            };
            
            this.updateDatasetInfo(info);
            this.showNotification('Dataset loaded!', 'success');
            
            // Switch to chat view
            this.showView('chat');
            Chat.addSystemMessage(`Dataset "${info.name}" loaded successfully. You can now ask questions about your data.`);
            
        } catch (error) {
            this.showNotification(`Failed to load dataset: ${error.message}`, 'error');
        }
    },
    
    /**
     * Set current dataset
     */
    setDataset(path, name) {
        this.currentDataset = path;
        this.updateDatasetInfo({
            name: name,
            path: path,
            rows: 'Pending',
            columns: 'Pending',
        });
    },
    
    /**
     * Update dataset info panel
     */
    updateDatasetInfo(info) {
        const card = document.getElementById('active-dataset');
        if (!card) return;
        
        if (!info) {
            card.innerHTML = `
                <p>No dataset selected</p>
                <button class="btn btn-small" onclick="App.showView('upload')">Upload Data</button>
            `;
            card.classList.add('empty');
            document.getElementById('stat-rows').textContent = '--';
            document.getElementById('stat-cols').textContent = '--';
            return;
        }
        
        card.innerHTML = `
            <div class="dataset-name">${info.name}</div>
            <div class="dataset-meta">${this.formatSize(info.size)}</div>
        `;
        card.classList.remove('empty');
        
        // Update stats
        document.getElementById('stat-rows').textContent = info.rows;
        document.getElementById('stat-cols').textContent = info.columns;
    },
    
    /**
     * Load analysis results
     */
    async loadAnalysisResults() {
        // This would be expanded in full implementation
        const results = document.getElementById('analysis-results');
        if (!results) return;
        
        results.innerHTML = `
            <div class="no-analysis">
                <p>Run an analysis to see results here</p>
                <button class="btn btn-primary" onclick="App.runAnalysis()">
                    🚀 Run Complete Analysis
                </button>
            </div>
        `;
    },
    
    /**
     * Run complete analysis
     */
    async runAnalysis() {
        if (!this.currentDataset) {
            this.showNotification('Please load a dataset first', 'warning');
            this.showView('upload');
            return;
        }
        
        this.showView('analysis');
        
        // Show progress
        const progress = document.getElementById('analysis-progress');
        progress.hidden = false;
        
        const stepsContainer = document.getElementById('progress-steps');
        const steps = [
            { id: 'load', title: 'Loading Data', description: 'Reading dataset into memory', status: 'running' },
            { id: 'eda', title: 'Exploratory Analysis', description: 'Generating descriptive statistics', status: 'pending' },
            { id: 'hypotheses', title: 'Hypothesis Generation', description: 'Creating testable hypotheses', status: 'pending' },
            { id: 'ml', title: 'ML Model Training', description: 'Training machine learning models', status: 'pending' },
            { id: 'dl', title: 'Neural Network', description: 'Training deep learning model', status: 'pending' },
            { id: 'report', title: 'Report Generation', description: 'Creating analysis report', status: 'pending' },
        ];
        
        stepsContainer.innerHTML = steps.map(step => `
            <div class="progress-step" id="step-${step.id}">
                <div class="step-indicator pending">${steps.indexOf(step) + 1}</div>
                <div class="step-content">
                    <div class="step-title">${step.title}</div>
                    <div class="step-description">${step.description}</div>
                </div>
            </div>
        `).join('');
        
        // Simulate analysis progress
        for (let i = 0; i < steps.length; i++) {
            const stepEl = document.getElementById(`step-${steps[i].id}`);
            const indicator = stepEl.querySelector('.step-indicator');
            
            indicator.classList.remove('pending');
            indicator.classList.add('running');
            
            await this.delay(1500);
            
            indicator.classList.remove('running');
            indicator.classList.add('completed');
        }
        
        this.showNotification('Analysis complete!', 'success');
    },
    
    /**
     * Generate unique ID
     */
    generateId() {
        return Math.random().toString(36).substring(2) + Date.now().toString(36);
    },
    
    /**
     * Format file size
     */
    formatSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    },
    
    /**
     * Delay helper
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    },
    
    /**
     * Update status indicator
     */
    updateStatus(status) {
        const dot = document.querySelector('.status-dot');
        const text = document.querySelector('.status-text');
        
        if (dot) {
            dot.className = 'status-dot ' + status;
        }
        if (text) {
            text.textContent = status === 'online' ? 'System Online' : 'System Offline';
        }
    },
    
    /**
     * Show notification
     */
    showNotification(message, type = 'info') {
        const container = document.getElementById('toast-container');
        if (!container) return;
        
        const notification = document.createElement('div');
        notification.className = `toast toast-${type}`;
        notification.innerHTML = `
            <span class="toast-icon">${type === 'success' ? '✓' : type === 'error' ? '✗' : type === 'warning' ? '⚠' : 'ℹ'}</span>
            <span class="toast-message">${message}</span>
        `;
        
        container.appendChild(notification);
        
        setTimeout(() => {
            notification.classList.add('fade-out');
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    },
};

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    App.init();
});

// Export
window.App = App;
