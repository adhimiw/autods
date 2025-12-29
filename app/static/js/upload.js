/**
 * Upload Module - DigiSF AutoDS Frontend
 * Handles file uploads and management
 */

const Upload = {
    zone: null,
    input: null,
    progress: null,
    list: null,
    
    /**
     * Initialize upload module
     */
    init() {
        this.zone = document.getElementById('upload-zone');
        this.input = document.getElementById('file-input');
        this.progress = document.getElementById('upload-progress');
        this.list = document.getElementById('upload-list');
        
        if (!this.zone || !this.input) {
            console.error('Upload elements not found');
            return;
        }
        
        // Drag and drop events
        this.zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            this.zone.classList.add('drag-over');
        });
        
        this.zone.addEventListener('dragleave', () => {
            this.zone.classList.remove('drag-over');
        });
        
        this.zone.addEventListener('drop', (e) => {
            e.preventDefault();
            this.zone.classList.remove('drag-over');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                this.handleFile(files[0]);
            }
        });
        
        // Click to browse
        this.zone.addEventListener('click', () => {
            this.input.click();
        });
        
        this.input.addEventListener('change', () => {
            if (this.input.files.length > 0) {
                this.handleFile(this.input.files[0]);
            }
        });
        
        // Browse button
        const browseBtn = document.getElementById('browse-btn');
        if (browseBtn) {
            browseBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.input.click();
            });
        }
        
        // Load recent uploads
        this.loadRecentUploads();
    },
    
    /**
     * Handle file selection
     */
    async handleFile(file) {
        // Validate file type
        const allowedTypes = ['.csv', '.xlsx', '.xls', '.json', '.parquet'];
        const ext = '.' + file.name.split('.').pop().toLowerCase();
        
        if (!allowedTypes.includes(ext)) {
            this.showNotification('Invalid file type. Please upload CSV, Excel, JSON, or Parquet files.', 'error');
            return;
        }
        
        // Validate file size (max 100MB)
        if (file.size > 100 * 1024 * 1024) {
            this.showNotification('File too large. Maximum size is 100MB.', 'error');
            return;
        }
        
        // Show progress
        this.progress.hidden = false;
        document.getElementById('upload-filename').textContent = file.name;
        document.getElementById('upload-percent').textContent = '0%';
        
        try {
            // Upload file
            const result = await Api.uploadFile('/upload', file, (percent) => {
                document.getElementById('upload-percent').textContent = percent + '%';
                document.getElementById('progress-fill').style.width = percent + '%';
            });
            
            // Add to recent uploads
            this.addToRecentUploads({
                name: file.name,
                size: file.size,
                type: ext,
                path: result.file_path,
                timestamp: new Date().toISOString(),
            });
            
            this.showNotification('File uploaded successfully!', 'success');
            
            // Update active dataset
            if (window.App) {
                window.App.setDataset(result.file_path, file.name);
            }
            
        } catch (error) {
            this.showNotification(`Upload failed: ${error.message}`, 'error');
        } finally {
            this.progress.hidden = true;
            this.input.value = '';
        }
    },
    
    /**
     * Add file to recent uploads
     */
    addToRecentUploads(fileData) {
        let uploads = JSON.parse(localStorage.getItem('recentUploads') || '[]');
        
        // Add new upload at the beginning
        uploads.unshift(fileData);
        
        // Keep only last 10
        uploads = uploads.slice(0, 10);
        
        localStorage.setItem('recentUploads', JSON.stringify(uploads));
        this.renderRecentUploads(uploads);
    },
    
    /**
     * Load recent uploads from localStorage
     */
    loadRecentUploads() {
        const uploads = JSON.parse(localStorage.getItem('recentUploads') || '[]');
        this.renderRecentUploads(uploads);
    },
    
    /**
     * Render recent uploads list
     */
    renderRecentUploads(uploads) {
        if (!this.list) return;
        
        if (uploads.length === 0) {
            this.list.innerHTML = '<p class="empty-message">No recent uploads</p>';
            return;
        }
        
        this.list.innerHTML = uploads.map(upload => `
            <div class="upload-item" data-path="${upload.path}">
                <div class="upload-item-icon">${this.getFileIcon(upload.type)}</div>
                <div class="upload-item-info">
                    <div class="upload-item-name">${upload.name}</div>
                    <div class="upload-item-meta">${this.formatSize(upload.size)}</div>
                </div>
                <button class="upload-item-btn" onclick="Upload.removeUpload('${upload.path}')">×</button>
            </div>
        `).join('');
    },
    
    /**
     * Remove upload from recent list
     */
    removeUpload(path) {
        let uploads = JSON.parse(localStorage.getItem('recentUploads') || '[]');
        uploads = uploads.filter(u => u.path !== path);
        localStorage.setItem('recentUploads', JSON.stringify(uploads));
        this.renderRecentUploads(uploads);
    },
    
    /**
     * Get file icon based on type
     */
    getFileIcon(type) {
        const icons = {
            '.csv': '📊',
            '.xlsx': '📈',
            '.xls': '📈',
            '.json': '📋',
            '.parquet': '📦',
        };
        return icons[type] || '📄';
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
     * Show notification
     */
    showNotification(message, type = 'info') {
        const container = document.getElementById('toast-container');
        if (!container) return;
        
        const notification = document.createElement('div');
        notification.className = `toast toast-${type}`;
        notification.innerHTML = `
            <span class="toast-icon">${type === 'success' ? '✓' : type === 'error' ? '✗' : 'ℹ'}</span>
            <span class="toast-message">${message}</span>
        `;
        
        container.appendChild(notification);
        
        setTimeout(() => {
            notification.classList.add('fade-out');
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    },
};

// Export
window.Upload = Upload;
