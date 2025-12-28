/**
 * DIGISF'26 Data Intelligence Agent - Frontend
 *
 * A React application for interacting with the data analyst agent.
 * Features chat interface, document management, and token visualization.
 *
 * Author: DIGISF'26 Proof of Concept
 */

import React, { useState, useEffect, useRef, useCallback } from 'react';
import ChatInterface from './components/ChatInterface';
import DataPanel from './components/DataPanel';
import TokenVisualizer from './components/TokenVisualizer';
import './App.css';

const API_BASE = 'http://localhost:8000';

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [apiKey, setApiKey] = useState('');
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [activeTab, setActiveTab] = useState('chat');
  const [tokenUsage, setTokenUsage] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);

  // Check system health on load
  useEffect(() => {
    checkHealth();
  }, []);

  const checkHealth = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/health/`);
      const data = await response.json();
      setSystemStatus(data);
    } catch (error) {
      setSystemStatus({ status: 'error', message: 'Backend not reachable' });
    }
  };

  const handleLogin = async () => {
    if (!apiKey.trim()) {
      alert('Please enter your Mistral API key');
      return;
    }

    try {
      const response = await fetch(`${API_BASE}/api/session/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_key: apiKey })
      });

      const data = await response.json();

      if (data.status === 'success') {
        setSessionId(data.session_id);
        setIsAuthenticated(true);
        localStorage.setItem('digisf_api_key', apiKey);
      } else {
        alert(`Error: ${data.message}`);
      }
    } catch (error) {
      alert(`Connection error: ${error.message}`);
    }
  };

  const handleLogout = () => {
    if (sessionId) {
      fetch(`${API_BASE}/api/session/${session_id}/`, { method: 'DELETE' });
    }
    setSessionId(null);
    setIsAuthenticated(false);
    setTokenUsage(null);
    localStorage.removeItem('digisf_api_key');
  };

  const updateTokenUsage = useCallback((usage) => {
    setTokenUsage(usage);
  }, []);

  if (!isAuthenticated) {
    return (
      <div className="login-container">
        <div className="login-card">
          <div className="login-header">
            <h1>DIGISF'26</h1>
            <h2>Data Intelligence Agent</h2>
            <p className="tagline">From Data to Intelligence</p>
          </div>

          <div className="login-form">
            <div className="form-group">
              <label htmlFor="apiKey">Mistral API Key</label>
              <input
                type="password"
                id="apiKey"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Enter your Mistral API key"
                autoComplete="off"
              />
              <span className="help-text">
                Get your API key from <a href="https://console.mistral.ai" target="_blank" rel="noopener noreferrer">Mistral Console</a>
              </span>
            </div>

            <button className="btn-primary" onClick={handleLogin}>
              Start Session
            </button>
          </div>

          <div className="login-footer">
            <div className="status-indicator">
              <span className={`status-dot ${systemStatus?.status === 'healthy' ? 'online' : 'offline'}`}></span>
              <span>{systemStatus?.status === 'healthy' ? 'System Online' : 'System Offline'}</span>
            </div>
          </div>
        </div>

        <div className="login-features">
          <h3>Features</h3>
          <ul>
            <li>Data Analysis & Visualization</li>
            <li>Natural Language Querying</li>
            <li>Automatic Code Generation</li>
            <li>Token Usage Tracking</li>
            <li>MCP Tool Integration</li>
          </ul>
        </div>
      </div>
    );
  }

  return (
    <div className="app-container">
      <header className="app-header">
        <div className="header-left">
          <h1>DIGISF'26</h1>
          <span className="header-subtitle">Data Intelligence Agent</span>
        </div>

        <nav className="header-nav">
          <button
            className={`nav-btn ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
          >
            Chat
          </button>
          <button
            className={`nav-btn ${activeTab === 'data' ? 'active' : ''}`}
            onClick={() => setActiveTab('data')}
          >
            Data
          </button>
          <button
            className={`nav-btn ${activeTab === 'tokens' ? 'active' : ''}`}
            onClick={() => setActiveTab('tokens')}
          >
            Tokens
          </button>
        </nav>

        <div className="header-right">
          <div className="session-info">
            <span className="session-id">Session: {sessionId?.substring(0, 8)}...</span>
          </div>
          <button className="btn-secondary" onClick={handleLogout}>
            End Session
          </button>
        </div>
      </header>

      <main className="app-main">
        {activeTab === 'chat' && (
          <ChatInterface
            sessionId={sessionId}
            apiKey={apiKey}
            onTokenUpdate={updateTokenUsage}
          />
        )}
        {activeTab === 'data' && (
          <DataPanel
            sessionId={sessionId}
            apiKey={apiKey}
          />
        )}
        {activeTab === 'tokens' && (
          <TokenVisualizer
            sessionId={sessionId}
            tokenUsage={tokenUsage}
          />
        )}
      </main>

      <footer className="app-footer">
        <div className="footer-left">
          <span>DIGISF'26 Conference - Proof of Concept</span>
        </div>
        <div className="footer-right">
          <span className="version">v1.0.0</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
