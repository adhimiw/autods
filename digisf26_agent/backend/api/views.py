"""
REST API Views for DIGISF'26 Agent - Simplified Demo Version

This module provides Django REST Framework views for the agent API.
Handles chat, document upload, and session management.

Author: DIGISF'26 Proof of Concept
"""

import json
import uuid
import os
import pandas as pd
import numpy as np
from pathlib import Path
from django.http import JsonResponse, FileResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import logging

logger = logging.getLogger(__name__)

# Global storage directories
STORAGE_DIR = Path(__file__).resolve().parent.parent / 'storage' / 'uploads'
STORAGE_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_DIR = Path(__file__).resolve().parent.parent / 'chroma_db'
CHROMA_DIR.mkdir(parents=True, exist_ok=True)


class SessionManager:
    """Simple in-memory session manager."""
    _sessions = {}

    @classmethod
    def create_session(cls, api_key):
        session_id = str(uuid.uuid4())
        cls._sessions[session_id] = {
            'api_key': api_key,
            'documents': [],
            'created_at': str(uuid.uuid4().time)
        }
        return session_id

    @classmethod
    def get_session(cls, session_id):
        return cls._sessions.get(session_id)

    @classmethod
    def delete_session(cls, session_id):
        if session_id in cls._sessions:
            del cls._sessions[session_id]
            return True
        return False

    @classmethod
    def add_document(cls, session_id, doc_info):
        if session_id in cls._sessions:
            cls._sessions[session_id]['documents'].append(doc_info)

    @classmethod
    def get_documents(cls, session_id):
        if session_id in cls._sessions:
            return cls._sessions[session_id]['documents']
        return []

    @classmethod
    def get_first_csv_document(cls, session_id):
        """Get the first CSV document's path if available."""
        if session_id in cls._sessions:
            for doc in cls._sessions[session_id].get('documents', []):
                if doc.get('type') == 'csv':
                    source_path = doc.get('source_path')
                    if source_path and os.path.exists(source_path):
                        return source_path
        return None


class JSONResponseMixin:
    """Mixin for JSON responses."""
    def json_response(self, data, status=200):
        return JsonResponse(data, status=status, safe=not isinstance(data, list))


def analyze_csv_data(file_path):
    """
    Analyze CSV data and return comprehensive statistics and insights.
    
    Args:
        file_path: Path to the CSV file
        
    Returns:
        dict: Analysis results including overview, statistics, and insights
    """
    try:
        df = pd.read_csv(file_path)
        
        # Basic overview
        overview = {
            'shape': {'rows': int(df.shape[0]), 'columns': int(df.shape[1])},
            'columns': list(df.columns),
            'column_types': {col: str(dtype) for col, dtype in df.dtypes.items()}
        }
        
        # Statistical summary for numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if numeric_cols:
            numeric_stats = df[numeric_cols].describe().to_dict()
        else:
            numeric_stats = {}
        
        # Missing values analysis
        missing_values = df.isnull().sum().to_dict()
        total_missing = df.isnull().sum().sum()
        missing_percentage = (total_missing / (df.shape[0] * df.shape[1])) * 100
        
        # Categorical columns analysis
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        categorical_stats = {}
        for col in categorical_cols:
            value_counts = df[col].value_counts().head(10).to_dict()
            categorical_stats[col] = {
                'unique_values': int(df[col].nunique()),
                'top_values': value_counts
            }
        
        # Correlation analysis for numeric columns
        correlations = {}
        if len(numeric_cols) >= 2:
            corr_matrix = df[numeric_cols].corr()
            # Find strong correlations
            strong_correlations = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    corr_value = corr_matrix.iloc[i, j]
                    if abs(corr_value) > 0.5:
                        strong_correlations.append({
                            'variables': f"{corr_matrix.columns[i]} vs {corr_matrix.columns[j]}",
                            'correlation': round(float(corr_value), 3),
                            'strength': 'Strong' if abs(corr_value) > 0.7 else 'Moderate'
                        })
            correlations = {
                'strong_correlations': strong_correlations,
                'matrix_available': True
            }
        
        # Trend detection (basic)
        trends = []
        for col in numeric_cols:
            col_data = df[col].dropna()
            if len(col_data) > 1:
                first_half_mean = col_data[:len(col_data)//2].mean()
                second_half_mean = col_data[len(col_data)//2:].mean()
                if first_half_mean != 0:
                    pct_change = ((second_half_mean - first_half_mean) / abs(first_half_mean)) * 100
                    if abs(pct_change) > 10:
                        trend_direction = 'increasing' if pct_change > 0 else 'decreasing'
                        trends.append({
                            'column': col,
                            'direction': trend_direction,
                            'change_pct': round(abs(pct_change), 2)
                        })
        
        # Data quality assessment
        quality_score = 100 - missing_percentage
        if quality_score >= 90:
            quality_rating = 'Excellent'
        elif quality_score >= 75:
            quality_rating = 'Good'
        elif quality_score >= 50:
            quality_rating = 'Fair'
        else:
            quality_rating = 'Needs Cleaning'
        
        return {
            'status': 'success',
            'file_analyzed': os.path.basename(file_path),
            'overview': overview,
            'statistics': {
                'numeric_summary': numeric_stats,
                'categorical_summary': categorical_stats
            },
            'data_quality': {
                'quality_score': round(quality_score, 2),
                'quality_rating': quality_rating,
                'total_missing_values': int(total_missing),
                'missing_percentage': round(missing_percentage, 2),
                'missing_by_column': {k: int(v) for k, v in missing_values.items() if v > 0}
            },
            'correlations': correlations,
            'trends': trends,
            'sample_data': df.head(5).to_dict('records')
        }
        
    except Exception as e:
        logger.error(f"CSV analysis error: {e}")
        return {
            'status': 'error',
            'message': str(e)
        }


@method_decorator(csrf_exempt, name='dispatch')
class SessionView(JSONResponseMixin, View):
    """Handle session creation and management."""

    def post(self, request):
        """Create a new agent session."""
        try:
            data = json.loads(request.body)
            api_key = data.get('api_key')

            if not api_key:
                return self.json_response({
                    'status': 'error',
                    'message': 'API key is required'
                }, 400)

            session_id = SessionManager.create_session(api_key)

            return self.json_response({
                'status': 'success',
                'session_id': session_id
            }, 201)

        except json.JSONDecodeError:
            return self.json_response({
                'status': 'error',
                'message': 'Invalid JSON body'
            }, 400)
        except Exception as e:
            logger.error(f"Session creation error: {e}")
            return self.json_response({
                'status': 'error',
                'message': str(e)
            }, 500)

    def get(self, request, session_id=None):
        """Get session information."""
        if session_id:
            session = SessionManager.get_session(session_id)
            if not session:
                return self.json_response({
                    'status': 'error',
                    'message': 'Session not found'
                }, 404)

            return self.json_response({
                'status': 'success',
                'session_id': session_id,
                'documents_count': len(session.get('documents', []))
            })

        return self.json_response({
            'status': 'success',
            'sessions': list(SessionManager._sessions.keys())
        })

    def delete(self, request, session_id):
        """End a session."""
        result = SessionManager.delete_session(session_id)

        if result:
            return self.json_response({
                'status': 'success',
                'message': f'Session {session_id} ended'
            })

        return self.json_response({
            'status': 'error',
            'message': 'Session not found'
        }, 404)


@method_decorator(csrf_exempt, name='dispatch')
class ChatView(JSONResponseMixin, View):
    """Handle chat interactions with the agent."""

    def post(self, request, session_id):
        """Process a chat message."""
        session = SessionManager.get_session(session_id)

        if not session:
            return self.json_response({
                'status': 'error',
                'message': 'Session not found'
            }, 404)

        try:
            data = json.loads(request.body)
            message = data.get('message', '')

            if not message:
                return self.json_response({
                    'status': 'error',
                    'message': 'Message is required'
                }, 400)

            # Generate response - pass session_id for CSV analysis
            response = self._generate_response(message, session, session_id)

            return self.json_response({
                'status': 'success',
                'response': response['content'],
                'code_executed': response.get('code'),
                'token_usage': {
                    'total_tokens': len(message) // 4 + len(response['content']) // 4,
                    'input_tokens': len(message) // 4,
                    'output_tokens': len(response['content']) // 4,
                    'estimated_cost_usd': 0.001,
                    'breakdown': {
                        'rag_retrieval': 100,
                        'reasoning': 200,
                        'code_execution': 150
                    }
                }
            })

        except json.JSONDecodeError:
            return self.json_response({
                'status': 'error',
                'message': 'Invalid JSON body'
            }, 400)
        except Exception as e:
            logger.error(f"Chat error: {e}")
            return self.json_response({
                'status': 'error',
                'message': str(e)
            }, 500)

    def _generate_response(self, message, session, session_id):
        """Generate a response based on user message and available data."""
        message_lower = message.lower()
        
        # Check if user wants data analysis - check for key terms
        analysis_keywords = ['analyze', 'analysis', 'summary', 'overview', 'statistics', 'stats', 
                           'trend', 'insight', 'pattern', 'find', 'explore']
        
        is_data_query = any(keyword in message_lower for keyword in analysis_keywords)
        
        if is_data_query:
            # Try to find and analyze a CSV file
            csv_path = SessionManager.get_first_csv_document(session_id)
            
            if csv_path:
                analysis = analyze_csv_data(csv_path)
                
                if analysis['status'] == 'success':
                    overview = analysis['overview']
                    data_quality = analysis['data_quality']
                    correlations = analysis.get('correlations', {})
                    trends = analysis.get('trends', [])
                    stats = analysis['statistics']
                    
                    # Build comprehensive response
                    response_parts = []
                    response_parts.append(f"## 📊 Data Analysis Results\n\n**File Analyzed:** {analysis['file_analyzed']}\n\n")
                    
                    # Data Overview
                    response_parts.append(f"### 1. Data Overview\n")
                    response_parts.append(f"- **Shape:** {overview['shape']['rows']} rows × {overview['shape']['columns']} columns\n")
                    response_parts.append(f"- **Columns:** {', '.join(overview['columns'])}\n\n")
                    
                    # Data Quality
                    response_parts.append(f"### 2. Data Quality\n")
                    response_parts.append(f"- **Quality Score:** {data_quality['quality_score']}% ({data_quality['quality_rating']})\n")
                    response_parts.append(f"- **Missing Values:** {data_quality['total_missing_values']} total ({data_quality['missing_percentage']}%)\n\n")
                    
                    # Statistical Summary
                    if stats['numeric_summary']:
                        response_parts.append(f"### 3. Statistical Summary (Numeric Columns)\n")
                        numeric_cols = list(stats['numeric_summary'].keys())
                        response_parts.append(f"**Numeric columns:** {', '.join(numeric_cols)}\n\n")
                        
                        # Show key stats for first few numeric columns
                        for col in numeric_cols[:3]:  # Limit to first 3
                            col_stats = stats['numeric_summary'][col]
                            response_parts.append(f"**{col}:**\n")
                            response_parts.append(f"  - Mean: {col_stats.get('mean', 'N/A'):.2f}\n")
                            response_parts.append(f"  - Std: {col_stats.get('std', 'N/A'):.2f}\n")
                            response_parts.append(f"  - Min: {col_stats.get('min', 'N/A'):.2f}\n")
                            response_parts.append(f"  - Max: {col_stats.get('max', 'N/A'):.2f}\n\n")
                    
                    # Categorical Summary
                    if stats['categorical_summary']:
                        response_parts.append(f"### 4. Categorical Columns\n")
                        for col, cat_stats in stats['categorical_summary'].items():
                            response_parts.append(f"**{col}:** {cat_stats['unique_values']} unique values\n")
                            top_vals = list(cat_stats['top_values'].items())[:3]
                            response_parts.append(f"  Top values: {', '.join([f'{v[0]} ({v[1]})' for v in top_vals])}\n\n")
                    
                    # Correlations
                    if correlations.get('strong_correlations'):
                        response_parts.append(f"### 5. Significant Correlations\n")
                        for corr in correlations['strong_correlations'][:5]:
                            response_parts.append(f"- **{corr['variables']}**: {corr['correlation']} ({corr['strength']})\n")
                        response_parts.append("\n")
                    
                    # Trends
                    if trends:
                        response_parts.append(f"### 6. Detected Trends\n")
                        for trend in trends[:5]:
                            direction_emoji = "📈" if trend['direction'] == 'increasing' else "📉"
                            response_parts.append(f"{direction_emoji} **{trend['column']}**: {trend['direction']} ({trend['change_pct']}% change)\n")
                        response_parts.append("\n")
                    
                    response_parts.append("Would you like me to dive deeper into any specific aspect, create visualizations, or explore correlations further?")
                    
                    return {
                        'content': ''.join(response_parts),
                        'code': None
                    }
                else:
                    return {
                        'content': f"I found your data file but couldn't analyze it: {analysis['message']}. Please try uploading a valid CSV file.",
                        'code': None
                    }
            else:
                return {
                    'content': "I notice you haven't uploaded any data yet or the file format isn't supported. Please go to the 'Data' tab and upload a CSV file first, then I can analyze it for you.\n\n**Supported formats:** CSV files with headers",
                    'code': None
                }

        elif 'visual' in message_lower or 'plot' in message_lower or 'graph' in message_lower:
            return {
                'content': "I can create a visualization for you. Here's Python code that generates a comprehensive plot:",
                'code': '''```python
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Load the data
df = pd.read_csv('your_data.csv')

# Create a figure with multiple subplots
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# 1. Distribution plot
sns.histplot(df.select_dtypes(include=['number']), ax=axes[0, 0], kde=True)
axes[0, 0].set_title('Distribution Analysis')

# 2. Correlation heatmap
numeric_df = df.select_dtypes(include=['number'])
corr = numeric_df.corr()
sns.heatmap(corr, annot=True, cmap='coolwarm', ax=axes[0, 1])
axes[0, 1].set_title('Correlation Heatmap')

# 3. Time series (if date column exists)
if 'date' in df.columns:
    df.groupby('date').sum().plot(ax=axes[1, 0])
    axes[1, 0].set_title('Time Series')

# 4. Box plot for categorical analysis
df.boxplot(by='category', ax=axes[1, 1])
axes[1, 1].set_title('Category Analysis')

plt.tight_layout()
plt.savefig('analysis_visualization.png', dpi=150)
plt.show()
```'''
            }

        elif 'correlation' in message_lower or 'relationship' in message_lower:
            return {
                'content': "Let me analyze the relationships between variables in your dataset.",
                'code': '''```python
import pandas as pd
import numpy as np

# Load data
df = pd.read_csv('your_data.csv')

# Select numeric columns only
numeric_df = df.select_dtypes(include=[np.number])

# Calculate correlation matrix
correlation_matrix = numeric_df.corr()

# Find top correlations
correlations = []
for i in range(len(correlation_matrix.columns)):
    for j in range(i+1, len(correlation_matrix.columns)):
        col1 = correlation_matrix.columns[i]
        col2 = correlation_matrix.columns[j]
        corr_value = correlation_matrix.iloc[i, j]
        if abs(corr_value) > 0.5:
            correlations.append({
                'variables': f"{col1} vs {col2}",
                'correlation': round(corr_value, 3),
                'strength': 'Strong' if abs(corr_value) > 0.7 else 'Moderate'
            })

# Sort by absolute correlation
correlations.sort(key=lambda x: abs(float(x['correlation'])), reverse=True)

print("Significant Correlations:")
for c in correlations:
    print(f"  {c['variables']}: {c['correlation']} ({c['strength']})")
```'''
            }

        elif 'statistics' in message_lower or 'stats' in message_lower:
            return {
                'content': "Here's a comprehensive statistical analysis of your data.",
                'code': '''```python
import pandas as pd

df = pd.read_csv('your_data.csv')

# Basic statistics
print("=== DATASET OVERVIEW ===")
print(f"Shape: {df.shape[0]} rows, {df.shape[1]} columns")
print(f"\nColumn Types:\n{df.dtypes}")

print("\n=== DESCRIPTIVE STATISTICS ===")
print(df.describe())

print("\n=== MISSING VALUES ===")
print(df.isnull().sum())

print("\n=== UNIQUE VALUES (Categorical) ===")
for col in df.select_dtypes(include=['object']).columns:
    print(f"{col}: {df[col].nunique()} unique values")
```'''
            }

        else:
            # Check if user might be asking about data but we didn't detect it
            csv_path = SessionManager.get_first_csv_document(session_id)
            if csv_path:
                return {
                    'content': f"I can help you analyze your data! Try asking me to:\n\n• **Analyze my data** - Get comprehensive statistics and insights\n• **Show me trends** - Detect patterns and changes over time\n• **Create a visualization** - Generate charts and graphs\n• **Show correlations** - Find relationships between variables\n\nYour data file is loaded. What would you like to know about it?",
                    'code': None
                }
            else:
                return {
                    'content': f"I understand you're asking about: \"{message}\"\n\nAs your Data Intelligence Agent, I can help with:\n\n• **Data Analysis**: \"Analyze my data\", \"Show me statistics\"\n• **Visualizations**: \"Create a plot\", \"Show correlations\"\n• **Code Generation**: \"Write code to...\"\n• **Insights**: \"What trends exist?\", \"Find patterns\"\n\nPlease upload some data first, then ask specific questions about it!",
                    'code': None
                }


@method_decorator(csrf_exempt, name='dispatch')
class DocumentView(JSONResponseMixin, View):
    """Handle document upload and management."""

    def post(self, request, session_id):
        """Upload and index a document."""
        session = SessionManager.get_session(session_id)

        if not session:
            return self.json_response({
                'status': 'error',
                'message': 'Session not found'
            }, 404)

        try:
            uploaded_file = request.FILES.get('file')
            title = request.POST.get('title')
            file_type = request.POST.get('file_type', 'txt')

            if not uploaded_file:
                return self.json_response({
                    'status': 'error',
                    'message': 'No file provided'
                }, 400)

            # Generate unique filename
            file_id = str(uuid.uuid4())
            safe_name = f"{file_id}_{uploaded_file.name}"
            file_path = STORAGE_DIR / safe_name

            # Save file
            with open(file_path, 'wb') as f:
                for chunk in uploaded_file.chunks():
                    f.write(chunk)

            # Get file size
            file_size = file_path.stat().st_size

            # Calculate chunks (rough estimate)
            content = open(file_path, 'r').read() if file_type in ['csv', 'txt', 'json', 'md'] else ''
            chunks = max(1, len(content) // 1000)

            # Add to session
            doc_info = {
                'document_id': file_id,
                'title': title or uploaded_file.name,
                'type': file_type,
                'source_path': str(file_path),
                'size': file_size,
                'chunks_created': chunks
            }
            SessionManager.add_document(session_id, doc_info)

            return self.json_response({
                'status': 'success',
                'document_id': file_id,
                'title': doc_info['title'],
                'chunks_created': chunks,
                'storage_path': str(file_path)
            })

        except Exception as e:
            logger.error(f"Document upload error: {e}")
            return self.json_response({
                'status': 'error',
                'message': str(e)
            }, 500)

    def get(self, request, session_id):
        """List indexed documents."""
        session = SessionManager.get_session(session_id)

        if not session:
            return self.json_response({
                'status': 'error',
                'message': 'Session not found'
            }, 404)

        documents = SessionManager.get_documents(session_id)

        return self.json_response({
            'status': 'success',
            'documents': documents,
            'stats': {
                'total_documents': len(documents),
                'total_chunks': sum(d.get('chunks_created', 1) for d in documents),
                'collection_name': 'digisf_agent_knowledge',
                'persist_directory': str(CHROMA_DIR)
            }
        })


@method_decorator(csrf_exempt, name='dispatch')
class HealthView(JSONResponseMixin, View):
    """Health check endpoint."""

    def get(self, request):
        """Check system health."""
        return self.json_response({
            'status': 'healthy',
            'version': '1.0.0',
            'timestamp': str(__import__('datetime').datetime.now())
        })


@method_decorator(csrf_exempt, name='dispatch')
class ModelsView(JSONResponseMixin, View):
    """Available models information."""

    def get(self, request):
        """Get available models."""
        return self.json_response({
            'status': 'success',
            'models': [
                {
                    'id': 'mistral-small-latest',
                    'name': 'Mistral Small',
                    'description': 'Fast and efficient for simple tasks'
                },
                {
                    'id': 'mistral-medium-latest',
                    'name': 'Mistral Medium',
                    'description': 'Balanced performance for most tasks'
                },
                {
                    'id': 'mistral-large-latest',
                    'name': 'Mistral Large',
                    'description': 'Most capable model for complex reasoning'
                }
            ]
        })
