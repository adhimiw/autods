/**
 * Data Panel Component
 *
 * Manages document uploads and data source management.
 *
 * Author: DIGISF'26 Proof of Concept
 */

import React, { useState, useEffect, useCallback } from 'react';
import './DataPanel.css';

const API_BASE = 'http://localhost:8000';

function DataPanel({ sessionId }) {
  const [documents, setDocuments] = useState([]);
  const [stats, setStats] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [dragOver, setDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  const loadDocuments = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/api/documents/${sessionId}/`);
      const data = await response.json();

      if (data.status === 'success') {
        setDocuments(data.documents || []);
        setStats(data.stats);
      }
    } catch (err) {
      console.error('Failed to load documents:', err);
      setError('Failed to load documents');
    }
  }, [sessionId]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const handleFileSelect = (event) => {
    const file = event.target.files[0];
    if (file) {
      setSelectedFile(file);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError('Please select a file first');
      return;
    }

    setIsUploading(true);
    setUploadProgress(0);
    setError(null);
    setSuccess(null);

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('title', selectedFile.name);

      // Determine file type
      const extension = selectedFile.name.split('.').pop().toLowerCase();
      formData.append('file_type', extension);

      const response = await fetch(`${API_BASE}/api/documents/${sessionId}/`, {
        method: 'POST',
        body: formData
      });

      const data = await response.json();

      if (data.status === 'success') {
        setSuccess(`Successfully uploaded "${data.title}" with ${data.chunks_created} chunks`);
        setSelectedFile(null);
        loadDocuments();
      } else {
        setError(`Upload failed: ${data.message}`);
      }

    } catch (err) {
      console.error('Upload error:', err);
      setError(`Upload failed: ${err.message}`);
    } finally {
      setIsUploading(false);
      setUploadProgress(100);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = () => {
    setDragOver(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);

    const file = e.dataTransfer.files[0];
    if (file) {
      setSelectedFile(file);
      setError(null);
    }
  };

  const handleDeleteDocument = async (docId) => {
    if (!confirm('Are you sure you want to delete this document?')) {
      return;
    }

    try {
      const response = await fetch(
        `${API_BASE}/api/documents/${sessionId}/${docId}/`,
        { method: 'DELETE' }
      );

      const data = await response.json();

      if (data.status === 'success') {
        setSuccess('Document deleted successfully');
        loadDocuments();
      } else {
        setError(`Delete failed: ${data.message}`);
      }
    } catch (err) {
      setError(`Delete failed: ${err.message}`);
    }
  };

  const getFileIcon = (type) => {
    const icons = {
      'csv': '📊',
      'json': '{}',
      'text': '📝',
      'pdf': '📕',
      'markdown': '📋',
      'python': '🐍',
      'sql': '🗄️'
    };
    return icons[type] || '📄';
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return '-';
    const kb = bytes / 1024;
    if (kb < 1024) return `${kb.toFixed(1)} KB`;
    return `${(kb / 1024).toFixed(1)} MB`;
  };

  return (
    <div className="data-panel">
      <div className="data-panel-header">
        <h2>Data Sources</h2>
        <button className="btn-refresh" onClick={loadDocuments}>
          Refresh
        </button>
      </div>

      <div className="data-panel-content">
        {/* Upload Section */}
        <div className="upload-section">
          <div
            className={`drop-zone ${dragOver ? 'drag-over' : ''} ${selectedFile ? 'has-file' : ''}`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <input
              type="file"
              id="file-upload"
              onChange={handleFileSelect}
              accept=".csv,.json,.txt,.md,.py,.sql"
              className="file-input"
            />

            <label htmlFor="file-upload" className="drop-zone-content">
              {selectedFile ? (
                <div className="selected-file">
                  <span className="file-icon">📄</span>
                  <div className="file-info">
                    <span className="file-name">{selectedFile.name}</span>
                    <span className="file-size">
                      {(selectedFile.size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                  <button
                    className="btn-change"
                    onClick={(e) => {
                      e.preventDefault();
                      document.getElementById('file-upload').click();
                    }}
                  >
                    Change
                  </button>
                </div>
              ) : (
                <>
                  <span className="upload-icon">📤</span>
                  <span className="upload-text">
                    Drag & drop a file or click to browse
                  </span>
                  <span className="upload-hint">
                    Supports CSV, JSON, TXT, MD, PY, SQL
                  </span>
                </>
              )}
            </label>
          </div>

          <button
            className="btn-upload"
            onClick={handleUpload}
            disabled={!selectedFile || isUploading}
          >
            {isUploading ? 'Uploading...' : 'Upload & Index'}
          </button>

          {isUploading && (
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          )}
        </div>

        {/* Status Messages */}
        {error && (
          <div className="alert alert-error">
            <span className="alert-icon">⚠️</span>
            {error}
            <button onClick={() => setError(null)}>×</button>
          </div>
        )}

        {success && (
          <div className="alert alert-success">
            <span className="alert-icon">✓</span>
            {success}
            <button onClick={() => setSuccess(null)}>×</button>
          </div>
        )}

        {/* Stats Section */}
        {stats && (
          <div className="stats-section">
            <h3>Vector Store Statistics</h3>
            <div className="stats-grid">
              <div className="stat-card">
                <span className="stat-value">{stats.total_documents}</span>
                <span className="stat-label">Documents</span>
              </div>
              <div className="stat-card">
                <span className="stat-value">{stats.total_chunks}</span>
                <span className="stat-label">Chunks</span>
              </div>
              <div className="stat-card">
                <span className="stat-value">{stats.collection_name}</span>
                <span className="stat-label">Collection</span>
              </div>
            </div>
          </div>
        )}

        {/* Documents List */}
        <div className="documents-section">
          <h3>Indexed Documents</h3>

          {documents.length === 0 ? (
            <div className="empty-documents">
              <span className="empty-icon">📂</span>
              <p>No documents indexed yet</p>
              <p className="empty-hint">
                Upload a file above to get started
              </p>
            </div>
          ) : (
            <div className="documents-list">
              {documents.map((doc) => (
                <div key={doc.document_id} className="document-item">
                  <div className="document-icon">
                    {getFileIcon(doc.type)}
                  </div>
                  <div className="document-info">
                    <span className="document-title">{doc.title}</span>
                    <span className="document-meta">
                      {doc.type.toUpperCase()} • {doc.source_path}
                    </span>
                  </div>
                  <div className="document-actions">
                    <button
                      className="btn-delete"
                      onClick={() => handleDeleteDocument(doc.document_id)}
                      title="Delete document"
                    >
                      🗑️
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Data Format Guide */}
        <div className="guide-section">
          <h3>Data Format Guide</h3>
          <div className="guide-cards">
            <div className="guide-card">
              <h4>CSV Files</h4>
              <p>Comma-separated values with headers. Each row becomes a data point.</p>
              <code>name,age,city,value{'\n'}John,30,NYC,100{'\n'}Jane,25,LA,150</code>
            </div>
            <div className="guide-card">
              <h4>JSON Files</h4>
              <p>Structured JSON data. Arrays become multiple records.</p>
              <code>{'[{"name": "John", "age": 30}, {"name": "Jane", "age": 25}]'}</code>
            </div>
            <div className="guide-card">
              <h4>Text Files</h4>
              <p>Plain text documents. Automatically chunked for RAG.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DataPanel;
