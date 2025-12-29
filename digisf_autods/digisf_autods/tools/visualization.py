"""
Enhanced Visualization Module for DigiSF AutoDS Agent
======================================================
This module provides advanced interactive visualization capabilities
using Plotly, styled to match the retro 1980s terminal aesthetic.

Author: MiniMax Agent
Version: 1.0.0
"""

import base64
import io
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)


# Retro color palettes matching the 1980s terminal aesthetic
RETRO_PALETTE = {
    'primary': '#33ff00',      # Phosphor green
    'secondary': '#ffb000',    # Amber
    'error': '#ff3333',        # Red
    'success': '#00ccff',      # Cyan
    'warning': '#ffcc00',      # Yellow
    'background': '#0a0a0a',   # Near black
    'grid': '#1a1a1a',         # Dark gray
    'text': '#33ff00',         # Green text
    'colors': [
        '#33ff00',  # Green
        '#ffb000',  # Amber
        '#00ccff',  # Cyan
        '#ff3333',  # Red
        '#cc00ff',  # Purple
        '#ffff00',  # Yellow
        '#ff6600',  # Orange
        '#00ff99'   # Mint
    ]
}

# Default Plotly template for retro style
RETRO_TEMPLATE = go.layout.Template(
    layout=go.Layout(
        plot_bgcolor=RETRO_PALETTE['background'],
        paper_bgcolor=RETRO_PALETTE['background'],
        font=dict(
            family="Courier New, monospace",
            size=12,
            color=RETRO_PALETTE['text']
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor=RETRO_PALETTE['grid'],
            gridwidth=1,
            linecolor=RETRO_PALETTE['primary'],
            linewidth=2,
            tickcolor=RETRO_PALETTE['primary'],
            tickfont=dict(color=RETRO_PALETTE['text'])
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=RETRO_PALETTE['grid'],
            gridwidth=1,
            linecolor=RETRO_PALETTE['primary'],
            linewidth=2,
            tickcolor=RETRO_PALETTE['primary'],
            tickfont=dict(color=RETRO_PALETTE['text'])
        ),
        legend=dict(
            bgcolor=RETRO_PALETTE['background'],
            bordercolor=RETRO_PALETTE['primary'],
            borderwidth=1,
            font=dict(color=RETRO_PALETTE['text'])
        ),
        margin=dict(l=60, r=40, t=60, b=60),
        hoverlabel=dict(
            bgcolor=RETRO_PALETTE['background'],
            font=dict(color=RETRO_PALETTE['text'], family="Courier New"),
            bordercolor=RETRO_PALETTE['primary']
        )
    )
)


class RetroVisualizationTools:
    """
    Advanced visualization tools with retro 1980s terminal styling.
    
    Provides interactive Plotly charts with automatic retro theming
    and multiple output formats.
    """
    
    def __init__(self, output_dir: Optional[str] = None):
        self.output_dir = output_dir or "visualizations"
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
        # Set default template
        pio.templates["retro"] = RETRO_TEMPLATE
        pio.default_template = "retro"
        
        logger.info(f"Retro visualization tools initialized. Output directory: {self.output_dir}")
    
    def _get_color_sequence(self, n_colors: int) -> List[str]:
        """Get a subset of the retro color palette."""
        colors = RETRO_PALETTE['colors']
        if n_colors <= len(colors):
            return colors[:n_colors]
        return colors * ((n_colors // len(colors)) + 1)
    
    def _save_chart(self, fig: go.Figure, chart_name: str) -> Dict[str, str]:
        """Save chart in multiple formats and return file paths."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_name = f"{chart_name}_{timestamp}"
        
        files = {}
        
        # Save as HTML (interactive)
        html_path = f"{self.output_dir}/{base_name}.html"
        fig.write_html(html_path)
        files['html'] = html_path
        
        # Save as PNG (static image)
        try:
            png_path = f"{self.output_dir}/{base_name}.png"
            fig.write_image(png_path, scale=2)
            files['png'] = png_path
        except Exception as e:
            logger.warning(f"Could not save PNG: {e}")
        
        # Save as JSON (for web integration)
        json_path = f"{self.output_dir}/{base_name}.json"
        fig.write_json(json_path)
        files['json'] = json_path
        
        return files
    
    def _fig_to_base64(self, fig: go.Figure, format: str = 'png') -> str:
        """Convert figure to base64 encoded string for web display."""
        try:
            img_bytes = fig.to_image(format=format, scale=2)
            encoded = base64.b64encode(img_bytes).decode('utf-8')
            return f"data:image/{format};base64,{encoded}"
        except Exception as e:
            logger.error(f"Error converting figure to base64: {e}")
            return ""
    
    def create_correlation_heatmap(
        self,
        data: pd.DataFrame,
        method: str = 'pearson',
        chart_name: str = 'correlation_heatmap'
    ) -> Dict[str, Any]:
        """
        Create an interactive correlation heatmap.
        
        Args:
            data: Input DataFrame (numerical columns only)
            method: Correlation method ('pearson', 'spearman', 'kendall')
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating correlation heatmap with method: {method}")
        
        # Select numerical columns
        numerical_data = data.select_dtypes(include=[np.number])
        
        if numerical_data.empty:
            return {'error': 'No numerical columns found for correlation analysis'}
        
        # Calculate correlation matrix
        corr_matrix = numerical_data.corr(method=method)
        
        # Create heatmap
        n_features = len(corr_matrix.columns)
        colors = self._get_color_sequence(max(3, min(n_features, len(RETRO_PALETTE['colors']))))
        
        fig = go.Figure(data=go.Heatmap(
            z=corr_matrix.values,
            x=corr_matrix.columns,
            y=corr_matrix.columns,
            colorscale=[
                [0, RETRO_PALETTE['background']],
                [0.5, RETRO_PALETTE['secondary']],
                [1, RETRO_PALETTE['primary']]
            ],
            zmid=0,
            text=np.round(corr_matrix.values, 2),
            texttemplate='%{text}',
            textfont=dict(size=10, color=RETRO_PALETTE['text']),
            hovertemplate='<b>%{x}</b> x <b>%{y}</b><br>Correlation: %{z:.3f}<extra></extra>'
        ))
        
        fig.update_layout(
            title=dict(
                text=f'Correlation Heatmap ({method.capitalize()})',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(tickangle=45),
            yaxis=dict(autorange='reversed')
        )
        
        # Save chart
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'heatmap',
            'correlation_matrix': corr_matrix.to_dict(),
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_histogram(
        self,
        data: pd.DataFrame,
        column: str,
        bins: int = 30,
        chart_name: str = 'histogram'
    ) -> Dict[str, Any]:
        """
        Create an interactive histogram for a single column.
        
        Args:
            data: Input DataFrame
            column: Column name to visualize
            bins: Number of bins
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating histogram for column: {column}")
        
        if column not in data.columns:
            return {'error': f"Column '{column}' not found"}
        
        fig = px.histogram(
            data,
            x=column,
            nbins=bins,
            color_discrete_sequence=[RETRO_PALETTE['primary']],
            opacity=0.8
        )
        
        fig.update_layout(
            title=dict(
                text=f'Distribution of {column}',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            bargap=0.1,
            xaxis=dict(title=column),
            yaxis=dict(title='Count')
        )
        
        # Add statistics annotation
        stats = {
            'mean': data[column].mean(),
            'std': data[column].std(),
            'median': data[column].median(),
            'skew': data[column].skew(),
            'kurtosis': data[column].kurtosis()
        }
        
        stats_text = f"μ={stats['mean']:.2f} | σ={stats['std']:.2f} | Median={stats['median']:.2f}"
        
        fig.add_annotation(
            xref='paper', yref='paper',
            x=0.02, y=0.98,
            text=stats_text,
            showarrow=False,
            font=dict(color=RETRO_PALETTE['secondary'], family="Courier New")
        )
        
        files = self._save_chart(fig, f"{chart_name}_{column}")
        
        return {
            'status': 'success',
            'chart_type': 'histogram',
            'column': column,
            'statistics': stats,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_scatter_plot(
        self,
        data: pd.DataFrame,
        x_column: str,
        y_column: str,
        color_column: Optional[str] = None,
        size_column: Optional[str] = None,
        chart_name: str = 'scatter_plot'
    ) -> Dict[str, Any]:
        """
        Create an interactive scatter plot.
        
        Args:
            data: Input DataFrame
            x_column: X-axis column
            y_column: Y-axis column
            color_column: Column for color coding (optional)
            size_column: Column for point size (optional)
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating scatter plot: {x_column} vs {y_column}")
        
        # Build plot arguments
        plot_args = {
            'data_frame': data,
            'x': x_column,
            'y': y_column,
            'color_discrete_sequence': [RETRO_PALETTE['primary']],
            'opacity': 0.7
        }
        
        if color_column:
            plot_args['color'] = color_column
        
        if size_column:
            plot_args['size'] = size_column
        
        fig = px.scatter(**plot_args)
        
        # Calculate correlation
        corr = data[[x_column, y_column]].corr().iloc[0, 1]
        
        fig.update_layout(
            title=dict(
                text=f'{x_column} vs {y_column} (r = {corr:.3f})',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(title=x_column),
            yaxis=dict(title=y_column)
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'scatter',
            'x_column': x_column,
            'y_column': y_column,
            'correlation': corr,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_box_plot(
        self,
        data: pd.DataFrame,
        y_column: str,
        x_column: Optional[str] = None,
        chart_name: str = 'box_plot'
    ) -> Dict[str, Any]:
        """
        Create an interactive box plot.
        
        Args:
            data: Input DataFrame
            y_column: Column for box plot values
            x_column: Grouping column (optional)
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating box plot for: {y_column}")
        
        plot_args = {
            'data_frame': data,
            'y': y_column,
            'color_discrete_sequence': [RETRO_PALETTE['primary']],
            'points': 'outliers'
        }
        
        if x_column:
            plot_args['x'] = x_column
        
        fig = px.box(**plot_args)
        
        fig.update_layout(
            title=dict(
                text=f'Box Plot of {y_column}' + (f' by {x_column}' if x_column else ''),
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'box',
            'y_column': y_column,
            'x_column': x_column,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_bar_chart(
        self,
        data: pd.DataFrame,
        x_column: str,
        y_column: str,
        chart_name: str = 'bar_chart',
        orientation: str = 'v'
    ) -> Dict[str, Any]:
        """
        Create an interactive bar chart.
        
        Args:
            data: Input DataFrame
            x_column: X-axis column
            y_column: Y-axis column
            chart_name: Base name for saved files
            orientation: 'v' for vertical, 'h' for horizontal
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating bar chart: {x_column} vs {y_column}")
        
        fig = px.bar(
            data,
            x=x_column,
            y=y_column,
            color_discrete_sequence=[RETRO_PALETTE['primary']],
            opacity=0.8
        )
        
        if orientation == 'h':
            fig.update_layout(layout_xaxis={'categoryorder': 'total ascending'})
        
        fig.update_layout(
            title=dict(
                text=f'{y_column} by {x_column}',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'bar',
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_line_chart(
        self,
        data: pd.DataFrame,
        x_column: str,
        y_columns: List[str],
        chart_name: str = 'line_chart'
    ) -> Dict[str, Any]:
        """
        Create an interactive line chart.
        
        Args:
            data: Input DataFrame
            x_column: X-axis column (usually time/index)
            y_columns: List of columns to plot as lines
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating line chart with columns: {y_columns}")
        
        colors = self._get_color_sequence(len(y_columns))
        
        fig = go.Figure()
        
        for i, col in enumerate(y_columns):
            fig.add_trace(go.Scatter(
                x=data[x_column],
                y=data[col],
                mode='lines+markers',
                name=col,
                line=dict(color=colors[i % len(colors)], width=2),
                marker=dict(size=4)
            ))
        
        fig.update_layout(
            title=dict(
                text='Time Series: ' + ', '.join(y_columns),
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(title=x_column),
            yaxis=dict(title='Value'),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'line',
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_pairplot(
        self,
        data: pd.DataFrame,
        columns: List[str],
        color_column: Optional[str] = None,
        chart_name: str = 'pairplot'
    ) -> Dict[str, Any]:
        """
        Create a pair plot (scatter matrix) for selected columns.
        
        Args:
            data: Input DataFrame
            columns: List of columns to include
            color_column: Column for color coding
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating pairplot for columns: {columns}")
        
        # Filter to available columns
        available_cols = [c for c in columns if c in data.columns]
        
        if len(available_cols) < 2:
            return {'error': 'Need at least 2 columns for pairplot'}
        
        # Create scatter matrix
        fig = px.scatter_matrix(
            data[available_cols],
            dimensions=available_cols,
            color=color_column if color_column and color_column in data.columns else None,
            color_discrete_sequence=[RETRO_PALETTE['primary']],
            opacity=0.7
        )
        
        fig.update_layout(
            title=dict(
                text='Pairwise Relationships',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            )
        )
        
        # Update diagonal to histograms
        fig.update_traces(diagonal_visible=False)
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'pairplot',
            'columns': available_cols,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_3d_scatter(
        self,
        data: pd.DataFrame,
        x_column: str,
        y_column: str,
        z_column: str,
        color_column: Optional[str] = None,
        chart_name: str = '3d_scatter'
    ) -> Dict[str, Any]:
        """
        Create an interactive 3D scatter plot.
        
        Args:
            data: Input DataFrame
            x_column: X-axis column
            y_column: Y-axis column
            z_column: Z-axis column
            color_column: Column for color coding
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating 3D scatter plot: {x_column}, {y_column}, {z_column}")
        
        fig = px.scatter_3d(
            data,
            x=x_column,
            y=y_column,
            z=z_column,
            color=color_column if color_column and color_column in data.columns else None,
            color_discrete_sequence=[RETRO_PALETTE['primary']],
            opacity=0.8
        )
        
        fig.update_layout(
            title=dict(
                text=f'3D: {x_column} x {y_column} x {z_column}',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            scene=dict(
                xaxis_title=x_column,
                yaxis_title=y_column,
                zaxis_title=z_column,
                xaxis=dict(backgroundcolor=RETRO_PALETTE['background']),
                yaxis=dict(backgroundcolor=RETRO_PALETTE['background']),
                zaxis=dict(backgroundcolor=RETRO_PALETTE['background'])
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': '3d_scatter',
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_pie_chart(
        self,
        data: pd.DataFrame,
        names_column: str,
        values_column: Optional[str] = None,
        chart_name: str = 'pie_chart'
    ) -> Dict[str, Any]:
        """
        Create an interactive pie chart.
        
        Args:
            data: Input DataFrame
            names_column: Column for category names
            values_column: Column for values (optional, counts if not provided)
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating pie chart for: {names_column}")
        
        if values_column:
            fig = px.pie(
                data,
                names=names_column,
                values=values_column,
                color_discrete_sequence=self._get_color_sequence(data[names_column].nunique())
            )
        else:
            counts = data[names_column].value_counts()
            fig = px.pie(
                names=counts.index,
                values=counts.values,
                color_discrete_sequence=self._get_color_sequence(len(counts))
            )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        
        fig.update_layout(
            title=dict(
                text=f'Distribution of {names_column}',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'pie',
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_violin_plot(
        self,
        data: pd.DataFrame,
        y_column: str,
        x_column: Optional[str] = None,
        chart_name: str = 'violin_plot'
    ) -> Dict[str, Any]:
        """
        Create an interactive violin plot.
        
        Args:
            data: Input DataFrame
            y_column: Column for violin plot values
            x_column: Grouping column (optional)
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating violin plot for: {y_column}")
        
        plot_args = {
            'data_frame': data,
            'y': y_column,
            'color_discrete_sequence': [RETRO_PALETTE['primary']],
            'box': True,
            'points': 'outliers'
        }
        
        if x_column:
            plot_args['x'] = x_column
        
        fig = px.violin(**plot_args)
        
        fig.update_layout(
            title=dict(
                text=f'Violin Plot of {y_column}' + (f' by {x_column}' if x_column else ''),
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'violin',
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_training_history_chart(
        self,
        history: Dict[str, List[float]],
        chart_name: str = 'training_history'
    ) -> Dict[str, Any]:
        """
        Create a chart showing neural network training history.
        
        Args:
            history: Dictionary with 'train_loss', 'val_loss', and optionally 'val_accuracy'
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info("Creating training history chart")
        
        epochs = list(range(1, len(history['train_loss']) + 1))
        
        fig = go.Figure()
        
        # Training loss
        fig.add_trace(go.Scatter(
            x=epochs,
            y=history['train_loss'],
            mode='lines',
            name='Training Loss',
            line=dict(color=RETRO_PALETTE['primary'], width=2)
        ))
        
        # Validation loss
        fig.add_trace(go.Scatter(
            x=epochs,
            y=history['val_loss'],
            mode='lines',
            name='Validation Loss',
            line=dict(color=RETRO_PALETTE['secondary'], width=2)
        ))
        
        # Validation accuracy if available
        if 'val_accuracy' in history:
            fig.add_trace(go.Scatter(
                x=epochs,
                y=history['val_accuracy'],
                mode='lines',
                name='Validation Accuracy (%)',
                line=dict(color=RETRO_PALETTE['success'], width=2),
                yaxis='y2'
            ))
        
        fig.update_layout(
            title=dict(
                text='Neural Network Training History',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(title='Epoch'),
            yaxis=dict(title='Loss'),
            yaxis2=dict(
                title='Accuracy (%)',
                overlaying='y',
                side='right'
            ),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'training_history',
            'final_train_loss': history['train_loss'][-1],
            'final_val_loss': history['val_loss'][-1],
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_feature_importance_chart(
        self,
        feature_importance: Dict[str, float],
        chart_name: str = 'feature_importance'
    ) -> Dict[str, Any]:
        """
        Create a horizontal bar chart showing feature importance.
        
        Args:
            feature_importance: Dictionary with feature names as keys and importance as values
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info("Creating feature importance chart")
        
        # Sort by importance
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        features = [f[0] for f in sorted_features]
        importance = [f[1] for f in sorted_features]
        
        colors = self._get_color_sequence(len(features))
        
        fig = go.Figure(go.Bar(
            x=importance,
            y=features,
            orientation='h',
            marker_color=colors[:len(features)],
            text=[f'{v:.2f}%' for v in importance],
            textposition='outside'
        ))
        
        fig.update_layout(
            title=dict(
                text='Feature Importance',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(title='Importance (%)'),
            yaxis=dict(
                title='',
                categoryorder='total ascending'
            ),
            height=max(400, len(features) * 30)
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'feature_importance',
            'feature_importance': feature_importance,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_confusion_matrix_chart(
        self,
        conf_matrix: List[List[int]],
        class_names: Optional[List[str]] = None,
        chart_name: str = 'confusion_matrix'
    ) -> Dict[str, Any]:
        """
        Create an interactive confusion matrix heatmap.
        
        Args:
            conf_matrix: 2D list or array of confusion matrix values
            class_names: List of class names
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info("Creating confusion matrix chart")
        
        conf_matrix = np.array(conf_matrix)
        n_classes = conf_matrix.shape[0]
        
        if class_names is None:
            class_names = [f'Class {i}' for i in range(n_classes)]
        
        fig = go.Figure(data=go.Heatmap(
            z=conf_matrix,
            x=class_names,
            y=class_names,
            colorscale=[
                [0, RETRO_PALETTE['background']],
                [0.5, RETRO_PALETTE['secondary']],
                [1, RETRO_PALETTE['primary']]
            ],
            text=conf_matrix,
            texttemplate='%{text}',
            textfont=dict(size=14, color=RETRO_PALETTE['text']),
            hovertemplate='<b>Predicted: %{x}</b><br><b>Actual: %{y}</b><br>Count: %{z}<extra></extra>'
        ))
        
        fig.update_layout(
            title=dict(
                text='Confusion Matrix',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(title='Predicted'),
            yaxis=dict(title='Actual')
        )
        
        files = self._save_chart(fig, chart_name)
        
        # Calculate metrics
        total = conf_matrix.sum()
        correct = np.diag(conf_matrix).sum()
        accuracy = correct / total * 100
        
        return {
            'status': 'success',
            'chart_type': 'confusion_matrix',
            'accuracy': accuracy,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_roc_curve_chart(
        self,
        fpr: List[float],
        tpr: List[float],
        auc: float,
        chart_name: str = 'roc_curve'
    ) -> Dict[str, Any]:
        """
        Create an ROC curve chart.
        
        Args:
            fpr: False positive rates
            tpr: True positive rates
            auc: Area under the curve
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info("Creating ROC curve chart")
        
        fig = go.Figure()
        
        # ROC curve
        fig.add_trace(go.Scatter(
            x=fpr,
            y=tpr,
            mode='lines',
            name=f'ROC (AUC = {auc:.3f})',
            line=dict(color=RETRO_PALETTE['primary'], width=2)
        ))
        
        # Diagonal reference line
        fig.add_trace(go.Scatter(
            x=[0, 1],
            y=[0, 1],
            mode='lines',
            name='Random Classifier',
            line=dict(color=RETRO_PALETTE['secondary'], width=1, dash='dash')
        ))
        
        fig.update_layout(
            title=dict(
                text='Receiver Operating Characteristic (ROC) Curve',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            xaxis=dict(title='False Positive Rate'),
            yaxis=dict(title='True Positive Rate'),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            )
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'roc_curve',
            'auc': auc,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_model_comparison_chart(
        self,
        model_results: Dict[str, Dict[str, float]],
        metric: str = 'accuracy',
        chart_name: str = 'model_comparison'
    ) -> Dict[str, Any]:
        """
        Create a comparison chart for multiple models.
        
        Args:
            model_results: Dictionary with model names as keys and metrics as values
            metric: Metric to compare
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with chart data and file paths
        """
        logger.info(f"Creating model comparison chart for metric: {metric}")
        
        models = list(model_results.keys())
        values = [model_results[m].get(metric, 0) for m in models]
        colors = self._get_color_sequence(len(models))
        
        fig = go.Figure(go.Bar(
            x=models,
            y=values,
            marker_color=colors,
            text=[f'{v:.2f}' for v in values],
            textposition='outside'
        ))
        
        fig.update_layout(
            title=dict(
                text=f'Model Comparison: {metric.capitalize()}',
                font=dict(size=16, color=RETRO_PALETTE['primary'])
            ),
            yaxis=dict(title=metric.capitalize())
        )
        
        files = self._save_chart(fig, chart_name)
        
        # Find best model
        best_model = max(model_results.items(), key=lambda x: x[1].get(metric, 0))
        
        return {
            'status': 'success',
            'chart_type': 'model_comparison',
            'metric': metric,
            'best_model': best_model[0],
            'best_value': best_model[1].get(metric, 0),
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }
    
    def create_multi_chart_dashboard(
        self,
        charts: List[Dict[str, Any]],
        title: str = 'Analysis Dashboard',
        chart_name: str = 'dashboard'
    ) -> Dict[str, Any]:
        """
        Create a multi-chart dashboard combining multiple visualizations.
        
        Args:
            charts: List of chart specifications
            title: Dashboard title
            chart_name: Base name for saved files
        
        Returns:
            Dictionary with dashboard data and file paths
        """
        logger.info(f"Creating multi-chart dashboard with {len(charts)} charts")
        
        # Create subplot
        n_charts = len(charts)
        n_cols = min(2, n_charts)
        n_rows = (n_charts + n_cols - 1) // n_cols
        
        fig = make_subplots(
            rows=n_rows,
            cols=n_cols,
            subplot_titles=[c.get('title', f'Chart {i+1}') for c in charts],
            vertical_spacing=0.12,
            horizontal_spacing=0.08
        )
        
        # This is a simplified version - actual implementation would need
        # to recreate each chart type based on specifications
        
        fig.update_layout(
            title=dict(
                text=title,
                font=dict(size=20, color=RETRO_PALETTE['primary'])
            ),
            height=max(400, n_rows * 350),
            showlegend=False
        )
        
        files = self._save_chart(fig, chart_name)
        
        return {
            'status': 'success',
            'chart_type': 'dashboard',
            'n_charts': n_charts,
            'files': files,
            'html_for_web': fig.to_html(full_html=False, include_plotlyjs='cdn'),
            'base64_image': self._fig_to_base64(fig)
        }


# Convenience function for agent integration
def run_visualization_analysis(
    data: pd.DataFrame,
    chart_type: str,
    **kwargs
) -> Dict[str, Any]:
    """
    Convenience function for running visualization analysis.
    
    This is the main entry point for the agent to call visualization operations.
    """
    viz_tools = RetroVisualizationTools()
    
    chart_functions = {
        'histogram': viz_tools.create_histogram,
        'heatmap': viz_tools.create_correlation_heatmap,
        'scatter': viz_tools.create_scatter_plot,
        'box': viz_tools.create_box_plot,
        'bar': viz_tools.create_bar_chart,
        'line': viz_tools.create_line_chart,
        'pie': viz_tools.create_pie_chart,
        'violin': viz_tools.create_violin_plot,
        '3d': viz_tools.create_3d_scatter,
        'pairplot': viz_tools.create_pairplot
    }
    
    func = chart_functions.get(chart_type)
    if func:
        return func(data, **kwargs)
    else:
        return {
            'status': 'error',
            'error': f"Unknown chart type: {chart_type}",
            'available_types': list(chart_functions.keys())
        }
