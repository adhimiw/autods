/**
 * Chat Interface Component
 *
 * Main chat interface for interacting with the data analyst agent.
 * Supports message history, code display, and streaming responses.
 *
 * Author: DIGISF'26 Proof of Concept
 */

import React, { useState, useRef, useEffect, useCallback } from 'react';
import CodeBlock from './CodeBlock';
import VizDisplay from './VizDisplay';
import './ChatInterface.css';

const API_BASE = 'http://localhost:8000';

function ChatInterface({ sessionId, apiKey, onTokenUpdate }) {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const messagesEndRef = useRef(null);
  const abortControllerRef = useRef(null);

  // Auto-scroll to bottom when new messages are added
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const addMessage = useCallback((role, content, metadata = {}) => {
    setMessages(prev => [...prev, {
      id: Date.now(),
      role,
      content,
      timestamp: new Date().toISOString(),
      metadata
    }]);
  }, []);

  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = inputMessage.trim();
    setInputMessage('');
    setIsLoading(true);

    // Add user message to chat
    addMessage('user', userMessage);

    try {
      abortControllerRef.current = new AbortController();

      const response = await fetch(`${API_BASE}/api/chat/${sessionId}/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: userMessage,
          return_steps: false
        }),
        signal: abortControllerRef.current.signal
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      if (data.status === 'error') {
        addMessage('assistant', `Error: ${data.message}`, { type: 'error' });
      } else {
        // Add assistant response
        addMessage('assistant', data.response, {
          code: data.code_executed,
          type: data.error ? 'error' : 'success'
        });

        // Update token usage
        if (data.token_usage) {
          onTokenUpdate(data.token_usage);
        }
      }

    } catch (error) {
      if (error.name === 'AbortError') {
        console.log('Request was aborted');
      } else {
        console.error('Chat error:', error);
        addMessage('assistant', `Error: ${error.message}`, { type: 'error' });
      }
    } finally {
      setIsLoading(false);
      abortControllerRef.current = null;
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleStopGeneration = () => {
    abortControllerRef.current?.abort();
    setIsLoading(false);
  };

  const exampleQueries = [
    "Analyze the uploaded data and show me summary statistics",
    "What trends do you see in the data?",
    "Create a visualization of the data",
    "Show me correlations between variables"
  ];

  const handleExampleQuery = (query) => {
    setInputMessage(query);
  };

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="chat-interface">
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <div className="empty-state">
              <div className="empty-icon">🤖</div>
              <h2>Data Intelligence Agent</h2>
              <p>Ask me questions about your data, generate insights, or create visualizations.</p>

              <div className="example-queries">
                <h3>Try asking:</h3>
                <div className="query-chips">
                  {exampleQueries.map((query, index) => (
                    <button
                      key={index}
                      className="query-chip"
                      onClick={() => handleExampleQuery(query)}
                    >
                      {query}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        ) : (
          messages.map((message) => (
            <div
              key={message.id}
              className={`message ${message.role === 'user' ? 'message-user' : 'message-assistant'}`}
            >
              <div className="message-header">
                <span className="message-role">
                  {message.role === 'user' ? 'You' : 'Agent'}
                </span>
                <span className="message-time">{formatTime(message.timestamp)}</span>
                {message.metadata?.type && (
                  <span className={`message-badge ${message.metadata.type}`}>
                    {message.metadata.type}
                  </span>
                )}
              </div>

              <div className="message-content">
                {message.metadata?.visualization && (
                  <VizDisplay
                    imageData={message.metadata.visualization.data}
                    description={message.metadata.visualization.description}
                  />
                )}
                
                {message.metadata?.code && (
                  <CodeBlock
                    code={message.metadata.code}
                    language="python"
                    title="Generated Code"
                  />
                )}

                <div className="message-text">
                  {message.content.split(/(```[\s\S]*?```)/g).map((part, index) => {
                    if (part.startsWith('```') && part.endsWith('```')) {
                      const match = part.match(/^```(\w+)?\n([\s\S]*?)\n```$/);
                      if (match) {
                        return (
                          <CodeBlock
                            key={index}
                            code={match[2]}
                            language={match[1] || 'text'}
                          />
                        );
                      }
                    }
                    return <span key={index}>{part}</span>;
                  })}
                </div>
              </div>
            </div>
          ))
        )}

        {isLoading && (
          <div className="message message-assistant message-loading">
            <div className="message-header">
              <span className="message-role">Agent</span>
              <span className="message-time">Processing...</span>
            </div>
            <div className="message-content">
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="chat-input-container">
        <div className="chat-input-wrapper">
          <textarea
            className="chat-input"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Ask about your data..."
            rows={3}
            disabled={isLoading}
          />
          <div className="input-actions">
            <div className="input-info">
              {inputMessage.length > 0 && (
                <span>{inputMessage.length} characters</span>
              )}
            </div>
            <div className="input-buttons">
              {isLoading ? (
                <button
                  className="btn-stop"
                  onClick={handleStopGeneration}
                >
                  Stop
                </button>
              ) : (
                <button
                  className="btn-send"
                  onClick={handleSendMessage}
                  disabled={!inputMessage.trim()}
                >
                  Send
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ChatInterface;
