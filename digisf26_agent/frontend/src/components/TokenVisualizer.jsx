/**
 * Token Visualizer Component
 *
 * Displays token usage statistics and cost analysis with visualizations.
 *
 * Author: DIGISF'26 Proof of Concept
 */

import React, { useState, useMemo } from 'react';
import './TokenVisualizer.css';

function TokenVisualizer({ sessionId, tokenUsage }) {
  const [timeRange, setTimeRange] = useState('session');

  const formatNumber = (num) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num.toString();
  };

  const calculateCost = (tokens, type = 'input') => {
    // Example pricing per 1M tokens
    const rates = {
      'mistral-small': { input: 1.0, output: 3.0 },
      'mistral-medium': { input: 2.0, output: 6.0 },
      'mistral-large': { input: 3.0, output: 9.0 },
      'mistral-embed': { input: 0.1, output: 0.0 }
    };

    const rate = rates['mistral-large'][type];
    return (tokens / 1000000) * rate;
  };

  const breakdownData = useMemo(() => {
    if (!tokenUsage?.breakdown) return [];

    const labels = {
      'rag_retrieval': 'RAG Retrieval',
      'reasoning': 'Reasoning',
      'code_generation': 'Code Generation',
      'code_execution': 'Code Execution',
      'tool_call': 'Tool Calls',
      'final_synthesis': 'Final Synthesis',
      'error_recovery': 'Error Recovery'
    };

    return Object.entries(tokenUsage.breakdown)
      .filter(([key]) => labels[key])
      .map(([key, value]) => ({
        label: labels[key] || key,
        value,
        percentage: tokenUsage.total_tokens
          ? ((value / tokenUsage.total_tokens) * 100).toFixed(1)
          : 0,
        cost: calculateCost(value, 'output')
      }));
  }, [tokenUsage]);

  const maxValue = Math.max(...breakdownData.map(d => d.value), 1);

  const costEstimate = useMemo(() => {
    if (!tokenUsage) return null;

    const inputCost = calculateCost(tokenUsage.input_tokens || 0, 'input');
    const outputCost = calculateCost(tokenUsage.output_tokens || 0, 'output');
    const totalCost = inputCost + outputCost;

    return {
      inputCost: inputCost.toFixed(4),
      outputCost: outputCost.toFixed(4),
      totalCost: totalCost.toFixed(4),
      per1kTokens: (totalCost / (tokenUsage.total_tokens / 1000)).toFixed(4)
    };
  }, [tokenUsage]);

  return (
    <div className="token-visualizer">
      <div className="token-visualizer-header">
        <h2>Token Usage & Cost Analysis</h2>
        <div className="time-range-selector">
          <button
            className={timeRange === 'session' ? 'active' : ''}
            onClick={() => setTimeRange('session')}
          >
            Session
          </button>
          <button
            className={timeRange === 'today' ? 'active' : ''}
            onClick={() => setTimeRange('today')}
          >
            Today
          </button>
        </div>
      </div>

      {!tokenUsage ? (
        <div className="token-empty">
          <div className="empty-state">
            <span className="empty-icon">📊</span>
            <h3>No Token Data Yet</h3>
            <p>
              Start a conversation with the agent to see token usage statistics.
            </p>
          </div>
        </div>
      ) : (
        <div className="token-content">
          {/* Summary Cards */}
          <div className="summary-cards">
            <div className="summary-card primary">
              <span className="card-label">Total Tokens</span>
              <span className="card-value">{formatNumber(tokenUsage.total_tokens)}</span>
              <span className="card-breakdown">
                {formatNumber(tokenUsage.input_tokens)} in / {formatNumber(tokenUsage.output_tokens)} out
              </span>
            </div>

            <div className="summary-card">
              <span className="card-label">Estimated Cost</span>
              <span className="card-value">${costEstimate?.totalCost}</span>
              <span className="card-breakdown">
                ${costEstimate?.inputCost} input + ${costEstimate?.outputCost} output
              </span>
            </div>

            <div className="summary-card">
              <span className="card-label">Cost per 1K Tokens</span>
              <span className="card-value">${costEstimate?.per1kTokens}</span>
              <span className="card-breakdown">
                Using Mistral Large rates
              </span>
            </div>
          </div>

          {/* Breakdown Chart */}
          <div className="breakdown-section">
            <h3>Token Breakdown by Type</h3>

            <div className="breakdown-chart">
              {breakdownData.map((item, index) => (
                <div key={index} className="chart-row">
                  <div className="chart-label">
                    <span className="label-text">{item.label}</span>
                    <span className="label-value">{formatNumber(item.value)}</span>
                  </div>
                  <div className="chart-bar-container">
                    <div
                      className="chart-bar"
                      style={{
                        width: `${(item.value / maxValue) * 100}%`,
                        backgroundColor: `hsl(${(index * 60) % 360}, 70%, 50%)`
                      }}
                    />
                  </div>
                  <div className="chart-percentage">
                    {item.percentage}%
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Cost Distribution */}
          <div className="cost-section">
            <h3>Cost Distribution</h3>
            <div className="cost-visualization">
              <div className="cost-pie">
                <svg viewBox="0 0 100 100">
                  {breakdownData.reduce((acc, item, index) => {
                    const percentage = (item.value / tokenUsage.total_tokens) * 100;
                    const startAngle = acc.currentAngle;
                    const endAngle = acc.currentAngle + (percentage * 3.6);

                    acc.segments.push(
                      <circle
                        key={index}
                        cx="50"
                        cy="50"
                        r="40"
                        fill="transparent"
                        stroke={`hsl(${(index * 60) % 360}, 70%, 50%)`}
                        strokeWidth="20"
                        strokeDasharray={`${percentage * 2.51} 251.2`}
                        strokeDashoffset={-startAngle * 2.51}
                        transform="rotate(-90 50 50)"
                      />
                    );

                    acc.currentAngle = endAngle;
                    return acc;
                  }, { segments: [], currentAngle: 0 }).segments}
                </svg>
                <div className="pie-center">
                  <span className="pie-label">Total</span>
                  <span className="pie-value">${costEstimate?.totalCost}</span>
                </div>
              </div>

              <div className="cost-legend">
                {breakdownData.map((item, index) => (
                  <div key={index} className="legend-item">
                    <span
                      className="legend-color"
                      style={{
                        backgroundColor: `hsl(${(index * 60) % 360}, 70%, 50%)`
                      }}
                    />
                    <span className="legend-label">{item.label}</span>
                    <span className="legend-value">${item.cost.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Efficiency Tips */}
          <div className="tips-section">
            <h3>Optimization Tips</h3>
            <div className="tips-grid">
              {tokenUsage.total_tokens > 50000 && (
                <div className="tip-card warning">
                  <span className="tip-icon">💡</span>
                  <div className="tip-content">
                    <h4>High Token Usage</h4>
                    <p>Consider breaking your query into smaller parts for better efficiency.</p>
                  </div>
                </div>
              )}

              {breakdownData.find(d => d.label === 'RAG Retrieval' && d.percentage > 30) && (
                <div className="tip-card info">
                  <span className="tip-icon">📚</span>
                  <div className="tip-content">
                    <h4>High Retrieval Overhead</h4>
                    <p>Try more specific queries to reduce retrieved context.</p>
                  </div>
                </div>
              )}

              {tokenUsage.estimated_cost_usd > 0.50 && (
                <div className="tip-card">
                  <span className="tip-icon">💰</span>
                  <div className="tip-content">
                    <h4>Cost Management</h4>
                    <p>
                      Current session cost: ${tokenUsage.estimated_cost_usd.toFixed(2)}.
                      Consider using smaller models for simple tasks.
                    </p>
                  </div>
                </div>
              )}

              <div className="tip-card success">
                <span className="tip-icon">✅</span>
                <div className="tip-content">
                  <h4>Best Practices</h4>
                  <ul>
                    <li>Use specific, focused questions</li>
                    <li>Upload relevant documents only</li>
                    <li>Break complex analyses into steps</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>

          {/* Pricing Reference */}
          <div className="pricing-section">
            <h3>Mistral API Pricing Reference</h3>
            <table className="pricing-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Input ($/1M)</th>
                  <th>Output ($/1M)</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Mistral Small</td>
                  <td>$1.00</td>
                  <td>$3.00</td>
                </tr>
                <tr>
                  <td>Mistral Medium</td>
                  <td>$2.00</td>
                  <td>$6.00</td>
                </tr>
                <tr className="current-model">
                  <td>Mistral Large</td>
                  <td>$3.00</td>
                  <td>$9.00</td>
                </tr>
                <tr>
                  <td>Mistral Embed</td>
                  <td>$0.10</td>
                  <td>-</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export default TokenVisualizer;
