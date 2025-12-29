/**
 * API Module - DigiSF AutoDS Frontend
 * Handles all API communication with the backend
 */

const API_BASE = '/api';

const Api = {
    /**
     * Make a GET request
     */
    async get(endpoint) {
        try {
            const response = await fetch(`${API_BASE}${endpoint}`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            return await response.json();
        } catch (error) {
            console.error(`API GET Error: ${endpoint}`, error);
            throw error;
        }
    },
    
    /**
     * Make a POST request
     */
    async post(endpoint, data) {
        try {
            const response = await fetch(`${API_BASE}${endpoint}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data),
            });
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            return await response.json();
        } catch (error) {
            console.error(`API POST Error: ${endpoint}`, error);
            throw error;
        }
    },
    
    /**
     * Upload a file
     */
    async uploadFile(endpoint, file, onProgress) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            const formData = new FormData();
            formData.append('file', file);
            
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable && onProgress) {
                    const percent = Math.round((e.loaded / e.total) * 100);
                    onProgress(percent);
                }
            });
            
            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        resolve(JSON.parse(xhr.responseText));
                    } catch (e) {
                        resolve({ success: true, message: 'Upload complete' });
                    }
                } else {
                    reject(new Error(`Upload failed: ${xhr.status}`));
                }
            });
            
            xhr.addEventListener('error', () => {
                reject(new Error('Upload failed'));
            });
            
            xhr.open('POST', `${API_BASE}${endpoint}`);
            xhr.send(formData);
        });
    },
    
    // API Endpoints
    endpoints: {
        status: '/status',
        datasets: '/datasets',
        analyze: '/analyze',
        chat: '/chat',
        visualize: (type) => `/visualize/${type}`,
    },
};

// Export for use in other modules
window.Api = Api;
