"""
REST API Views for DIGISF'26 Agent - Simplified Demo Version

This module provides Django REST Framework views for the agent API.
Handles chat, document upload, and session management.

Author: DIGISF'26 Proof of Concept
"""

import json
import uuid
import os
import subprocess
import base64
import io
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
VIZ_DIR = Path(__file__).resolve().parent.parent / 'storage' / 'visualizations'
VIZ_DIR.mkdir(parents=True, exist_ok=True)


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


def generate_visualization(csv_path, message, session_id):
    """
    Generate a visualization based on user request and return the image.
    
    Args:
        csv_path: Path to the CSV file
        message: User's message describing what to visualize
        session_id: Session ID for tracking
        
    Returns:
        dict: Contains image data (base64), filename, and any error
    """
    try:
        # Load the data
        df = pd.read_csv(csv_path)
        data_columns = list(df.columns)
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
        
        # Determine what type of visualization to create based on the message
        message_lower = message.lower()
        
        # Generate Python code for visualization
        viz_code = _create_viz_code(df, message_lower, numeric_cols, categorical_cols, csv_path)
        
        # Execute the visualization code
        result = _execute_viz_code(viz_code)
        
        if result['status'] == 'success':
            # Generate unique filename
            viz_id = str(uuid.uuid4())
            filename = f"{viz_id}_viz.png"
            filepath = VIZ_DIR / filename
            
            # Decode and save the image
            image_data = base64.b64decode(result['image_base64'])
            with open(filepath, 'wb') as f:
                f.write(image_data)
            
            return {
                'status': 'success',
                'image_filename': filename,
                'image_base64': result['image_base64'],
                'description': result.get('description', 'Visualization generated successfully')
            }
        else:
            return {
                'status': 'error',
                'message': result.get('message', 'Failed to generate visualization')
            }
            
    except Exception as e:
        logger.error(f"Visualization generation error: {e}")
        return {
            'status': 'error',
            'message': str(e)
        }


def _create_viz_code(df, message_lower, numeric_cols, categorical_cols, csv_path):
    """Create Python visualization code based on the user's request."""
    
    # Get the CSV filename for the code - use the actual path
    csv_filename = csv_path
    
    # Determine visualization type
    if 'distribution' in message_lower or 'histogram' in message_lower:
        return f'''
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

df = pd.read_csv('{csv_filename}')

numeric_cols = {numeric_cols}
categorical_cols = {categorical_cols}

fig, axes = plt.subplots(2, 2, figsize=(14, 10))
plt.suptitle('Distribution Analysis of Your Data', fontsize=14, fontweight='bold')

# 1. Histogram of first numeric column
if len(numeric_cols) > 0:
    col = numeric_cols[0]
    sns.histplot(df[col], kde=True, ax=axes[0, 0], color='steelblue')
    axes[0, 0].set_title(f'Distribution of {{col}}')
    axes[0, 0].set_xlabel(col)
    axes[0, 0].set_ylabel('Frequency')

# 2. Box plot for numeric columns
if len(numeric_cols) >= 2:
    df[numeric_cols[:3]].boxplot(ax=axes[0, 1])
    axes[0, 1].set_title('Box Plot (First 3 Numeric Columns)')
    axes[0, 1].set_ylabel('Value')

# 3. Count plot for categorical columns
if len(categorical_cols) > 0:
    col = categorical_cols[0]
    value_counts = df[col].value_counts().head(10)
    axes[1, 0].bar(value_counts.index, value_counts.values, color='coral')
    axes[1, 0].set_title(f'{{col}} Distribution (Top 10)')
    axes[1, 0].tick_params(axis='x', rotation=45)

# 4. Correlation heatmap
if len(numeric_cols) >= 2:
    corr = df[numeric_cols].corr()
    sns.heatmap(corr, annot=True, cmap='coolwarm', ax=axes[1, 1], fmt='.2f')
    axes[1, 1].set_title('Correlation Heatmap')

plt.tight_layout()

buf = io.BytesIO()
plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
buf.seek(0)
print(base64.b64encode(buf.read()).decode('utf-8'))
'''
    
    elif 'correlation' in message_lower or 'heatmap' in message_lower:
        return f'''
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

df = pd.read_csv('{csv_filename}')

numeric_cols = {numeric_cols}

fig, ax = plt.subplots(figsize=(10, 8))

# Correlation heatmap
if len(numeric_cols) >= 2:
    corr = df[numeric_cols].corr()
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(corr, mask=mask, annot=True, cmap='RdBu_r', center=0,
                square=True, linewidths=0.5, fmt='.2f', ax=ax,
                annot_kws={{'size': 10}})
    ax.set_title('Correlation Matrix Heatmap', fontsize=14, fontweight='bold')

plt.tight_layout()

buf = io.BytesIO()
plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
buf.seek(0)
print(base64.b64encode(buf.read()).decode('utf-8'))
'''
    
    elif 'bar' in message_lower or 'category' in message_lower:
        return f'''
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

df = pd.read_csv('{csv_filename}')

categorical_cols = {categorical_cols}
numeric_cols = {numeric_cols}

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
plt.suptitle('Category Analysis', fontsize=14, fontweight='bold')

# 1. Bar chart of first categorical column
if len(categorical_cols) > 0:
    col = categorical_cols[0]
    value_counts = df[col].value_counts()
    colors = sns.color_palette('pastel', len(value_counts))
    axes[0].bar(value_counts.index, value_counts.values, color=colors)
    axes[0].set_title(f'{{col}} Distribution')
    axes[0].tick_params(axis='x', rotation=45)
    axes[0].set_xlabel(col)
    axes[0].set_ylabel('Count')

# 2. Grouped bar chart (categorical vs numeric)
if len(categorical_cols) > 0 and len(numeric_cols) > 0:
    col = categorical_cols[0]
    num_col = numeric_cols[0]
    df.groupby(col)[num_col].mean().plot(kind='bar', ax=axes[1], color='steelblue')
    axes[1].set_title(f'Average {{num_col}} by {{col}}')
    axes[1].tick_params(axis='x', rotation=45)

plt.tight_layout()

buf = io.BytesIO()
plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
buf.seek(0)
print(base64.b64encode(buf.read()).decode('utf-8'))
'''
    
    elif 'scatter' in message_lower or 'relationship' in message_lower:
        return f'''
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

df = pd.read_csv('{csv_filename}')

numeric_cols = {numeric_cols}

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
plt.suptitle('Relationship Analysis', fontsize=14, fontweight='bold')

# 1. Scatter plot of first two numeric columns
if len(numeric_cols) >= 2:
    x_col = numeric_cols[0]
    y_col = numeric_cols[1]
    sns.scatterplot(data=df, x=x_col, y=y_col, ax=axes[0], alpha=0.6, color='steelblue')
    axes[0].set_title(f'{{x_col}} vs {{y_col}}')
    
    # Add trend line
    z = np.polyfit(df[x_col], df[y_col], 1)
    p = np.poly1d(z)
    axes[0].plot(df[x_col].sort_values(), p(df[x_col].sort_values()), 
                 "r--", alpha=0.8, label='Trend line')
    axes[0].legend()

# 2. Pair plot for first 3 numeric columns
if len(numeric_cols) >= 3:
    sns.scatterplot(data=df, x=numeric_cols[0], y=numeric_cols[2], 
                    size=numeric_cols[1] if len(numeric_cols) > 2 else None,
                    ax=axes[1], alpha=0.6, color='coral')
    axes[1].set_title(f'{{numeric_cols[0]}} vs {{numeric_cols[2]}}')

plt.tight_layout()

buf = io.BytesIO()
plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
buf.seek(0)
print(base64.b64encode(buf.read()).decode('utf-8'))
'''
    
    elif 'time' in message_lower or 'trend' in message_lower or 'line' in message_lower:
        return f'''
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

df = pd.read_csv('{csv_filename}')

numeric_cols = {numeric_cols}

fig, axes = plt.subplots(2, 2, figsize=(14, 10))
plt.suptitle('Trend Analysis', fontsize=14, fontweight='bold')

# 1. Line plot for numeric columns
if len(numeric_cols) >= 2:
    for col in numeric_cols[:3]:
        axes[0, 0].plot(range(len(df)), df[col], label=col, alpha=0.7)
    axes[0, 0].set_title('Line Plot (First 3 Numeric Columns)')
    axes[0, 0].legend()
    axes[0, 0].set_xlabel('Index')

# 2. Area chart
if len(numeric_cols) > 0:
    axes[0, 1].stackplot(range(len(df)), [df[col] for col in numeric_cols[:3]],
                         labels=numeric_cols[:3], alpha=0.8)
    axes[0, 1].set_title('Area Chart')
    axes[0, 1].legend(loc='upper left')

# 3. Rolling average trend
if len(numeric_cols) > 0:
    col = numeric_cols[0]
    rolling_mean = df[col].rolling(window=10).mean()
    axes[1, 0].plot(df[col], alpha=0.5, label='Original')
    axes[1, 0].plot(rolling_mean, color='red', linewidth=2, label='Rolling Mean (10)')
    axes[1, 0].set_title(f'{{col}} Trend with Rolling Average')
    axes[1, 0].legend()

# 4. Ranked bar chart
if len(numeric_cols) > 0:
    col = numeric_cols[0]
    top_values = df[col].nlargest(10)
    axes[1, 1].barh(range(len(top_values)), top_values.values, color='teal')
    axes[1, 1].set_yticks(range(len(top_values)))
    axes[1, 1].set_yticklabels([f'Row {{i}}' for i in top_values.index])
    axes[1, 1].set_title(f'Top 10 {{col}} Values')
    axes[1, 1].set_xlabel(col)

plt.tight_layout()

buf = io.BytesIO()
plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
buf.seek(0)
print(base64.b64encode(buf.read()).decode('utf-8'))
'''
    
    else:
        # Default comprehensive visualization
        return f'''
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

df = pd.read_csv('{csv_filename}')

numeric_cols = {numeric_cols}
categorical_cols = {categorical_cols}

fig, axes = plt.subplots(2, 3, figsize=(18, 12))
plt.suptitle('Data Overview & Visualization', fontsize=16, fontweight='bold')

# 1. Data shape info
axes[0, 0].text(0.5, 0.5, f"Data Shape: {{df.shape[0]}} rows × {{df.shape[1]}} columns\\n\\nNumeric columns: {{len(numeric_cols)}}\\nCategorical columns: {{len(categorical_cols)}}", 
                ha='center', va='center', fontsize=12, 
                transform=axes[0, 0].transAxes,
                bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.8))
axes[0, 0].set_title('Data Overview', fontsize=12)
axes[0, 0].axis('off')

# 2. Histogram of first numeric
if len(numeric_cols) > 0:
    col = numeric_cols[0]
    sns.histplot(df[col], kde=True, ax=axes[0, 1], color='steelblue')
    axes[0, 1].set_title(f'Distribution of {{col}}')

# 3. Correlation heatmap
if len(numeric_cols) >= 2:
    corr = df[numeric_cols].corr()
    sns.heatmap(corr, annot=True, cmap='coolwarm', ax=axes[0, 2], fmt='.2f')
    axes[0, 2].set_title('Correlation Matrix')

# 4. Box plot
if len(numeric_cols) > 0:
    df[numeric_cols[:3]].boxplot(ax=axes[1, 0])
    axes[1, 0].set_title('Box Plot (Numeric Columns)')

# 5. Categorical distribution
if len(categorical_cols) > 0:
    col = categorical_cols[0]
    value_counts = df[col].value_counts().head(8)
    axes[1, 1].pie(value_counts.values, labels=value_counts.index, autopct='%1.1f%%',
                   colors=sns.color_palette('pastel', len(value_counts)))
    axes[1, 1].set_title(f'{{col}} Distribution')

# 6. Missing values
missing = df.isnull().sum()
missing = missing[missing > 0]
if len(missing) > 0:
    axes[1, 2].bar(missing.index, missing.values, color='coral')
    axes[1, 2].set_title('Missing Values')
    axes[1, 2].tick_params(axis='x', rotation=45)
else:
    axes[1, 2].text(0.5, 0.5, 'No missing values!\\n\\nData Quality: Excellent', 
                    ha='center', va='center', fontsize=12,
                    transform=axes[1, 2].transAxes,
                    bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.8))
    axes[1, 2].axis('off')

plt.tight_layout()

buf = io.BytesIO()
plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
buf.seek(0)
print(base64.b64encode(buf.read()).decode('utf-8'))
'''


def _execute_viz_code(viz_code):
    """Execute visualization code and return base64-encoded image."""
    try:
        # Create a temporary Python script
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(viz_code)
            script_path = f.name
        
        try:
            # Execute with timeout
            result = subprocess.run(
                ['python3', script_path],
                capture_output=True,
                text=True,
                timeout=30,
                env={**os.environ, 'MPLBACKEND': 'Agg'}
            )
            
            if result.returncode != 0:
                return {
                    'status': 'error',
                    'message': f"Execution error: {result.stderr}"
                }
            
            # The output should be the base64-encoded image
            output = result.stdout.strip()
            if output:
                return {
                    'status': 'success',
                    'image_base64': output
                }
            else:
                return {
                    'status': 'error',
                    'message': "No output generated from visualization code"
                }
                
        finally:
            # Clean up temporary file
            os.unlink(script_path)
            
    except subprocess.TimeoutExpired:
        return {
            'status': 'error',
            'message': "Visualization generation timed out (>30 seconds)"
        }
    except Exception as e:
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
                'visualization': response.get('visualization'),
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

        elif 'visual' in message_lower or 'plot' in message_lower or 'graph' in message_lower or 'chart' in message_lower or 'visualization' in message_lower:
            # Check if we have a CSV file loaded
            csv_path = SessionManager.get_first_csv_document(session_id)
            
            if csv_path:
                # Generate actual visualization
                viz_result = generate_visualization(csv_path, message, session_id)
                
                if viz_result['status'] == 'success':
                    return {
                        'content': f"Here's a visualization of your data:\n\nI've created a comprehensive chart showing key patterns in your dataset. You can see distributions, correlations, and categorical breakdowns all in one view.",
                        'code': None,
                        'visualization': {
                            'type': 'image',
                            'data': viz_result['image_base64'],
                            'description': viz_result.get('description', 'Data Visualization')
                        }
                    }
                else:
                    return {
                        'content': f"I tried to create a visualization but encountered an issue: {viz_result['message']}. Let me provide code you can run manually instead:",
                        'code': '''```python
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# Load your data
df = pd.read_csv('your_data.csv')

# Create visualizations
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Distribution plot
numeric_df = df.select_dtypes(include=['number'])
for i, col in enumerate(numeric_df.columns[:2]):
    sns.histplot(df[col], kde=True, ax=axes[0, i])
    axes[0, i].set_title(f'Distribution of {col}')

# Correlation heatmap
corr = numeric_df.corr()
sns.heatmap(corr, annot=True, cmap='coolwarm', ax=axes[1, 0])
axes[1, 0].set_title('Correlation Heatmap')

# Box plot
df.boxplot(ax=axes[1, 1])
axes[1, 1].set_title('Box Plot')

plt.tight_layout()
plt.savefig('visualization.png', dpi=150)
plt.show()
```'''
                    }
            else:
                return {
                    'content': "Please upload a CSV file first, then I can create visualizations for you. Go to the 'Data' tab and upload your data file.",
                    'code': None
                }

        elif 'correlation' in message_lower or 'relationship' in message_lower:
            # Check if we have a CSV file loaded
            csv_path = SessionManager.get_first_csv_document(session_id)
            
            if csv_path:
                # Generate correlation visualization
                viz_result = generate_visualization(csv_path, "correlation heatmap", session_id)
                
                if viz_result['status'] == 'success':
                    return {
                        'content': "Here's a correlation heatmap showing relationships between all numeric variables in your data:\n\n**Key Findings:**\n• Red colors indicate positive correlations\n• Blue colors indicate negative correlations\n• Values close to 1 or -1 are strong correlations",
                        'code': None,
                        'visualization': {
                            'type': 'image',
                            'data': viz_result['image_base64'],
                            'description': 'Correlation Heatmap'
                        }
                    }
            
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
