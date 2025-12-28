import React, { useState, useCallback, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Upload, FileText, Activity, Brain, BarChart3, 
  Lightbulb, CheckCircle, AlertCircle, Loader2,
  Play, Settings, Download, RefreshCw, ChevronRight,
  Database, Zap, Target, TrendingUp, Shield
} from 'lucide-react';
import { useDropzone } from 'react-dropzone';
import axios from 'axios';
import './index.css';

// API Configuration
const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

// Phase Icons
const PHASE_ICONS = {
  data_ingestion: Database,
  data_cleaning: Shield,
  exploratory_analysis: BarChart3,
  hypothesis_discovery: Brain,
  hypothesis_testing: Target,
  model_building: Activity,
  insight_generation: Lightbulb,
  explanation_generation: FileText,
  report_generation: FileText
};

// Color mappings for charts
const CHART_COLORS = [
  '#89b4fa', // primary blue
  '#cba6f7', // secondary purple
  '#a6e3a1', // success green
  '#f9e2af', // warning yellow
  '#f38ba8', // error pink
  '#89dceb', // info cyan
];

function App() {
  const [activeTab, setActiveTab] = useState('upload');
  const [uploadedFile, setUploadedFile] = useState(null);
  const [analysisProgress, setAnalysisProgress] = useState(null);
  const [currentPhase, setCurrentPhase] = useState(null);
  const [results, setResults] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState(null);

  // File upload handler
  const onDrop = useCallback((acceptedFiles) => {
    const file = acceptedFiles[0];
    if (file) {
      setUploadedFile(file);
      setError(null);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
      'application/json': ['.json'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx']
    },
    maxFiles: 1
  });

  // Start analysis
  const startAnalysis = async () => {
    if (!uploadedFile) return;
    
    setIsAnalyzing(true);
    setError(null);
    setResults(null);
    setAnalysisProgress({
      phases: {},
      current_phase: 'data_ingestion',
      status: 'running'
    });

    const formData = new FormData();
    formData.append('file', uploadedFile);
    formData.append('output', 'aidas_results');

    try {
      // Simulated progress for demo (replace with real WebSocket in production)
      const phases = [
        'data_ingestion', 'data_cleaning', 'exploratory_analysis',
        'hypothesis_discovery', 'hypothesis_testing', 'model_building',
        'insight_generation', 'explanation_generation', 'report_generation'
      ];

      for (let i = 0; i < phases.length; i++) {
        setCurrentPhase(phases[i]);
        
        // Simulate API call
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        setAnalysisProgress(prev => ({
          ...prev,
          current_phase: phases[i],
          phases: {
            ...prev.phases,
            [phases[i]]: { status: 'success', progress: 100 }
          }
        }));
      }

      // For demo purposes, load sample results
      const demoResults = await loadDemoResults();
      setResults(demoResults);
      
    } catch (err) {
      setError(err.response?.data?.error || 'Analysis failed. Please try again.');
    } finally {
      setIsAnalyzing(false);
      setCurrentPhase(null);
    }
  };

  // Load demo results for demonstration
  const loadDemoResults = async () => {
    return {
      status: 'success',
      session_id: 'demo_' + Date.now(),
      total_duration: 45.2,
      data_summary: {
        rows: 53940,
        columns: 10,
        dtypes: { numeric: 7, categorical: 3 }
      },
      quality_report: {
        quality_score: 0.997,
        issues_found: ['146 duplicate rows removed'],
        missing_values: 0
      },
      hypotheses: {
        total: 13,
        significant: 13,
        findings: [
          {
            statement: 'Strong correlation between carat and price',
            p_value: 0.0000,
            effect_size: 0.92,
            explanation: 'Carat weight has a very strong positive relationship with diamond price'
          },
          {
            statement: 'Price varies significantly across cut quality',
            p_value: 0.0000,
            effect_size: 0.15,
            explanation: 'Better cut quality significantly impacts diamond pricing'
          },
          {
            statement: 'Strong correlation between depth and table',
            p_value: 0.0000,
            effect_size: 0.72,
            explanation: 'Depth and table measurements are strongly related'
          }
        ]
      },
      models: {
        built: 2,
        best_model: 'Random Forest Regressor',
        metrics: {
          accuracy: 0.88,
          f1_score: 0.88,
          roc_auc: 0.95
        },
        feature_importance: [
          { feature: 'carat', importance: 0.62 },
          { feature: 'cut', importance: 0.15 },
          { feature: 'color', importance: 0.12 },
          { feature: 'clarity', importance: 0.08 },
          { feature: 'depth', importance: 0.03 }
        ]
      },
      insights: [
        {
          category: 'Key Finding',
          title: 'Carat is the Primary Price Driver',
          description: 'Carat weight accounts for 62% of price variation',
          recommendation: 'Focus on carat optimization for pricing strategies',
          impact: 'high'
        },
        {
          category: 'Data Quality',
          title: 'Clean Dataset',
          description: '99.7% data quality with only 146 duplicates removed',
          recommendation: 'Data is ready for production use',
          impact: 'medium'
        },
        {
          category: 'Model Performance',
          title: 'High Prediction Accuracy',
          description: 'Random Forest achieves 88% accuracy',
          recommendation: 'Model is suitable for production deployment',
          impact: 'high'
        }
      ],
      explanation: `## Analysis Summary

This autonomous analysis examined 53,940 diamond records across 10 variables. The data quality was excellent at 99.7%.

### Key Statistical Findings

We discovered 13 statistically significant relationships in the data. The most important finding is that carat weight is the primary driver of diamond price, accounting for 62% of price variation.

### Predictive Model Performance

The Random Forest model achieved 88% accuracy in predicting diamond prices, with an ROC-AUC score of 0.95.

### Recommendations

1. Focus on carat weight optimization for pricing strategies
2. Consider cut quality improvements to increase perceived value
3. Deploy the Random Forest model for automated pricing`
    };
  };

  // Download results
  const downloadResults = async (format) => {
    if (!results) return;
    
    try {
      if (format === 'json') {
        const blob = new Blob([JSON.stringify(results, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `aidas_results_${results.session_id}.json`;
        a.click();
      } else if (format === 'md') {
        const blob = new Blob([results.explanation], { type: 'text/markdown' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `aidas_report_${results.session_id}.md`;
        a.click();
      }
    } catch (err) {
      setError('Failed to download results');
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <div className="logo">
            <Brain className="logo-icon" />
            <div className="logo-text">
              <h1>AIDAS</h1>
              <span>Autonomous Intelligence for Data Analysis & Science</span>
            </div>
          </div>
          <nav className="nav-tabs">
            {['upload', 'dashboard', 'insights', 'models'].map(tab => (
              <button
                key={tab}
                className={`nav-tab ${activeTab === tab ? 'active' : ''}`}
                onClick={() => setActiveTab(tab)}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="main-content">
        <AnimatePresence mode="wait">
          {/* Upload Tab */}
          {activeTab === 'upload' && (
            <motion.div
              key="upload"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="upload-section"
            >
              <div className="upload-container">
                <div className="upload-header">
                  <Upload className="upload-icon" />
                  <h2>Upload Your Dataset</h2>
                  <p>Drag and drop your CSV, JSON, or Excel file to start autonomous analysis</p>
                </div>
                
                <div
                  {...getRootProps()}
                  className={`dropzone ${isDragActive ? 'active' : ''} ${uploadedFile ? 'has-file' : ''}`}
                >
                  <input {...getInputProps()} />
                  {uploadedFile ? (
                    <div className="file-info">
                      <FileText className="file-icon" />
                      <div className="file-details">
                        <span className="file-name">{uploadedFile.name}</span>
                        <span className="file-size">
                          {(uploadedFile.size / 1024).toFixed(1)} KB
                        </span>
                      </div>
                      <CheckCircle className="check-icon" />
                    </div>
                  ) : (
                    <div className="dropzone-content">
                      <div className="dropzone-icon">
                        <Upload size={48} />
                      </div>
                      <p className="dropzone-text">
                        {isDragActive ? 'Drop your file here' : 'Drag & drop your file here'}
                      </p>
                      <p className="dropzone-subtext">or click to browse</p>
                      <div className="supported-formats">
                        <span className="badge badge-primary">CSV</span>
                        <span className="badge badge-primary">JSON</span>
                        <span className="badge badge-primary">Excel</span>
                      </div>
                    </div>
                  )}
                </div>

                {error && (
                  <div className="error-message">
                    <AlertCircle size={20} />
                    <span>{error}</span>
                  </div>
                )}

                {uploadedFile && !isAnalyzing && (
                  <motion.button
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="btn btn-primary btn-lg"
                    onClick={startAnalysis}
                  >
                    <Play size={20} />
                    Start Autonomous Analysis
                  </motion.button>
                )}

                {isAnalyzing && (
                  <div className="analysis-progress">
                    <div className="progress-header">
                      <Loader2 className="spinner" />
                      <span>Analyzing dataset...</span>
                    </div>
                    <div className="progress-phases">
                      {[
                        'data_ingestion', 'data_cleaning', 'exploratory_analysis',
                        'hypothesis_discovery', 'hypothesis_testing', 'model_building',
                        'insight_generation', 'explanation_generation', 'report_generation'
                      ].map((phase, index) => {
                        const Icon = PHASE_ICONS[phase] || Activity;
                        const isComplete = analysisProgress?.phases?.[phase]?.status === 'success';
                        const isCurrent = currentPhase === phase;
                        
                        return (
                          <motion.div
                            key={phase}
                            className={`progress-phase ${isComplete ? 'complete' : ''} ${isCurrent ? 'current' : ''}`}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.1 }}
                          >
                            <div className="phase-icon">
                              {isComplete ? <CheckCircle size={16} /> : <Icon size={16} />}
                            </div>
                            <span className="phase-name">{phase.replace(/_/g, ' ')}</span>
                          </motion.div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              {/* Quick Stats */}
              <div className="quick-stats">
                <div className="stat-card">
                  <Activity size={24} />
                  <div className="stat-content">
                    <span className="stat-value">10K+</span>
                    <span className="stat-label">Rows per second</span>
                  </div>
                </div>
                <div className="stat-card">
                  <Brain size={24} />
                  <div className="stat-content">
                    <span className="stat-value">50+</span>
                    <span className="stat-label">Statistical tests</span>
                  </div>
                </div>
                <div className="stat-card">
                  <Target size={24} />
                  <div className="stat-content">
                    <span className="stat-value">95%</span>
                    <span className="stat-label">Average accuracy</span>
                  </div>
                </div>
              </div>
            </motion.div>
          )}

          {/* Dashboard Tab */}
          {activeTab === 'dashboard' && (
            <motion.div
              key="dashboard"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="dashboard-section"
            >
              {!results ? (
                <div className="empty-state">
                  <BarChart3 size={64} />
                  <h3>No Analysis Results</h3>
                  <p>Upload a dataset to see analysis results here</p>
                </div>
              ) : (
                <div className="dashboard-grid">
                  {/* Data Summary Card */}
                  <div className="card data-summary-card">
                    <div className="card-header">
                      <Database size={20} />
                      <h3>Data Summary</h3>
                    </div>
                    <div className="card-body">
                      <div className="summary-metrics">
                        <div className="metric">
                          <span className="metric-value">{results.data_summary.rows.toLocaleString()}</span>
                          <span className="metric-label">Total Rows</span>
                        </div>
                        <div className="metric">
                          <span className="metric-value">{results.data_summary.columns}</span>
                          <span className="metric-label">Columns</span>
                        </div>
                        <div className="metric">
                          <span className="metric-value">{results.data_summary.dtypes.numeric}</span>
                          <span className="metric-label">Numeric</span>
                        </div>
                        <div className="metric">
                          <span className="metric-value">{results.data_summary.dtypes.categorical}</span>
                          <span className="metric-label">Categorical</span>
                        </div>
                      </div>
                      <div className="quality-indicator">
                        <div className="quality-score">
                          <span className="score-label">Data Quality</span>
                          <span className="score-value">{(results.quality_report.quality_score * 100).toFixed(1)}%</span>
                        </div>
                        <div className="progress">
                          <div 
                            className="progress-bar" 
                            style={{ width: `${results.quality_report.quality_score * 100}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Model Performance Card */}
                  <div className="card model-performance-card">
                    <div className="card-header">
                      <Activity size={20} />
                      <h3>Model Performance</h3>
                    </div>
                    <div className="card-body">
                      <div className="best-model">
                        <span className="model-name">{results.models.best_model}</span>
                        <span className="badge badge-success">Best Model</span>
                      </div>
                      <div className="model-metrics">
                        <div className="model-metric">
                          <div className="metric-circle" style={{ '--progress': `${results.models.metrics.accuracy * 100}%` }}>
                            <span>{(results.models.metrics.accuracy * 100).toFixed(0)}%</span>
                          </div>
                          <span className="metric-label">Accuracy</span>
                        </div>
                        <div className="model-metric">
                          <div className="metric-circle" style={{ '--progress': `${results.models.metrics.f1_score * 100}%` }}>
                            <span>{(results.models.metrics.f1_score * 100).toFixed(0)}%</span>
                          </div>
                          <span className="metric-label">F1 Score</span>
                        </div>
                        <div className="model-metric">
                          <div className="metric-circle" style={{ '--progress': `${results.models.metrics.roc_auc * 100}%` }}>
                            <span>{(results.models.metrics.roc_auc * 100).toFixed(0)}%</span>
                          </div>
                          <span className="metric-label">ROC-AUC</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Feature Importance Card */}
                  <div className="card feature-importance-card">
                    <div className="card-header">
                      <TrendingUp size={20} />
                      <h3>Feature Importance</h3>
                    </div>
                    <div className="card-body">
                      <div className="feature-list">
                        {results.models.feature_importance.map((feature, index) => (
                          <div key={feature.feature} className="feature-item">
                            <div className="feature-info">
                              <span className="feature-rank">#{index + 1}</span>
                              <span className="feature-name">{feature.feature}</span>
                            </div>
                            <div className="feature-bar-container">
                              <div 
                                className="feature-bar"
                                style={{ width: `${feature.importance * 100}%` }}
                              />
                            </div>
                            <span className="feature-importance">{(feature.importance * 100).toFixed(1)}%</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Key Findings Card */}
                  <div className="card findings-card">
                    <div className="card-header">
                      <Lightbulb size={20} />
                      <h3>Key Statistical Findings</h3>
                    </div>
                    <div className="card-body">
                      <div className="findings-list">
                        {results.hypotheses.findings.map((finding, index) => (
                          <div key={index} className="finding-item">
                            <div className="finding-header">
                              <span className="finding-index">{index + 1}</span>
                              <div className="finding-meta">
                                <span className="finding-statement">{finding.statement}</span>
                                <div className="finding-stats">
                                  <span className="badge badge-primary">p={finding.p_value.toFixed(4)}</span>
                                  <span className="badge badge-success">effect={finding.effect_size.toFixed(2)}</span>
                                </div>
                              </div>
                            </div>
                            <p className="finding-explanation">{finding.explanation}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </motion.div>
          )}

          {/* Insights Tab */}
          {activeTab === 'insights' && (
            <motion.div
              key="insights"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="insights-section"
            >
              {!results ? (
                <div className="empty-state">
                  <Lightbulb size={64} />
                  <h3>No Insights Yet</h3>
                  <p>Complete an analysis to see actionable insights</p>
                </div>
              ) : (
                <div className="insights-grid">
                  {results.insights.map((insight, index) => (
                    <motion.div
                      key={index}
                      className={`insight-card ${insight.impact}`}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.1 }}
                    >
                      <div className="insight-header">
                        <span className={`badge badge-${insight.impact === 'high' ? 'success' : 'warning'}`}>
                          {insight.impact.toUpperCase()}
                        </span>
                        <span className="insight-category">{insight.category}</span>
                      </div>
                      <h3 className="insight-title">{insight.title}</h3>
                      <p className="insight-description">{insight.description}</p>
                      <div className="insight-recommendation">
                        <Zap size={16} />
                        <span>{insight.recommendation}</span>
                      </div>
                    </motion.div>
                  ))}
                </div>
              )}
            </motion.div>
          )}

          {/* Models Tab */}
          {activeTab === 'models' && (
            <motion.div
              key="models"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="models-section"
            >
              {!results ? (
                <div className="empty-state">
                  <Activity size={64} />
                  <h3>No Models Built</h3>
                  <p>Run an analysis to build and evaluate models</p>
                </div>
              ) : (
                <div className="models-content">
                  <div className="model-header">
                    <div className="model-info">
                      <h2>{results.models.best_model}</h2>
                      <span className="badge badge-success">Best Performing</span>
                    </div>
                    <div className="model-actions">
                      <button className="btn btn-secondary" onClick={() => downloadResults('json')}>
                        <Download size={16} />
                        Export JSON
                      </button>
                      <button className="btn btn-secondary" onClick={() => downloadResults('md')}>
                        <Download size={16} />
                        Export Report
                      </button>
                    </div>
                  </div>
                  
                  <div className="model-metrics-grid">
                    <div className="metric-card">
                      <span className="metric-value">{(results.models.metrics.accuracy * 100).toFixed(1)}%</span>
                      <span className="metric-label">Accuracy</span>
                    </div>
                    <div className="metric-card">
                      <span className="metric-value">{(results.models.metrics.f1_score * 100).toFixed(1)}%</span>
                      <span className="metric-label">F1 Score</span>
                    </div>
                    <div className="metric-card">
                      <span className="metric-value">{(results.models.metrics.roc_auc * 100).toFixed(1)}%</span>
                      <span className="metric-label">ROC-AUC</span>
                    </div>
                    <div className="metric-card">
                      <span className="metric-value">{results.models.built}</span>
                      <span className="metric-label">Models Built</span>
                    </div>
                  </div>

                  <div className="explanation-section card">
                    <div className="card-header">
                      <FileText size={20} />
                      <h3>Natural Language Explanation</h3>
                    </div>
                    <div className="card-body">
                      <div className="explanation-content">
                        {results.explanation.split('\n').map((line, index) => {
                          if (line.startsWith('## ')) {
                            return <h2 key={index}>{line.replace('## ', '')}</h2>;
                          } else if (line.startsWith('### ')) {
                            return <h3 key={index}>{line.replace('### ', '')}</h3>;
                          } else if (line.startsWith('- ')) {
                            return <li key={index}>{line.replace('- ', '')}</li>;
                          } else if (line.trim()) {
                            return <p key={index}>{line}</p>;
                          }
                          return null;
                        })}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      {/* Footer */}
      <footer className="footer">
        <div className="footer-content">
          <span>AIDAS v1.0.0 - Autonomous Intelligence for Data Analysis & Science</span>
          <span className="footer-links">
            <a href="#docs">Documentation</a>
            <a href="#api">API</a>
            <a href="#github">GitHub</a>
          </span>
        </div>
      </footer>
    </div>
  );
}

export default App;
