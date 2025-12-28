/**
 * API Client for DIGISF'26 Frontend
 *
 * Handles all API communication with the backend.
 *
 * Author: DIGISF'26 Proof of Concept
 */

const API_BASE = 'http://localhost:8000';

class APIClient {
  constructor(baseUrl = API_BASE) {
    this.baseUrl = baseUrl;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;

    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || `HTTP error! status: ${response.status}`);
      }

      return data;
    } catch (error) {
      console.error(`API Error [${endpoint}]:`, error);
      throw error;
    }
  }

  // Session Management
  async createSession(apiKey) {
    return this.request('/api/session/', {
      method: 'POST',
      body: JSON.stringify({ api_key: apiKey }),
    });
  }

  async getSession(sessionId) {
    return this.request(`/api/session/${sessionId}/`);
  }

  async deleteSession(sessionId) {
    return this.request(`/api/session/${sessionId}/`, {
      method: 'DELETE',
    });
  }

  // Chat Operations
  async sendMessage(sessionId, message, returnSteps = false) {
    return this.request(`/api/chat/${sessionId}/`, {
      method: 'POST',
      body: JSON.stringify({
        message,
        return_steps: returnSteps,
      }),
    });
  }

  // Document Operations
  async uploadDocument(sessionId, file, title, fileType) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', title);
    formData.append('file_type', fileType);

    const response = await fetch(`${this.baseUrl}/api/documents/${sessionId}/`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Upload failed');
    }

    return response.json();
  }

  async getDocuments(sessionId) {
    return this.request(`/api/documents/${sessionId}/`);
  }

  async deleteDocument(sessionId, docId) {
    return this.request(`/api/documents/${sessionId}/${docId}/`, {
      method: 'DELETE',
    });
  }

  // System Operations
  async healthCheck() {
    return this.request('/api/health/');
  }

  async getModels() {
    return this.request('/api/models/');
  }
}

// Create singleton instance
const api = new APIClient();

export default api;

// Export class for custom instances
export { APIClient };
