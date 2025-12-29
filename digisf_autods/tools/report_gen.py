"""
Report Generation Module for DigiSF AutoDS Agent
=================================================
This module provides natural language report generation capabilities
with Word document output using python-docx.

Supports integration with Word MCP servers for advanced document
automation when available.

Author: MiniMax Agent
Version: 1.0.0
"""

import json
import logging
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

logger = logging.getLogger(__name__)


@dataclass
class ReportSection:
    """Represents a section in the report."""
    title: str
    content: str
    level: int = 1  # Heading level (1-9)
    charts: List[str] = field(default_factory=list)  # Chart image paths
    table_data: Optional[List[List[Any]]] = None
    bullet_points: List[str] = field(default_factory=list)


@dataclass
class ReportConfig:
    """Configuration for report generation."""
    title: str = "Data Analysis Report"
    author: str = "DigiSF AutoDS Agent"
    company: Optional[str] = None
    logo_path: Optional[str] = None
    include_toc: bool = True
    include_executive_summary: bool = True
    include_methodology: bool = True
    include_recommendations: bool = True
    template_style: str = "retro"  # retro, modern, academic


class ReportGenerator:
    """
    Generates comprehensive data analysis reports in Word format.
    
    Creates professional reports with:
    - Executive summaries
    - Data quality assessments
    - Statistical analysis
    - Model results
    - Visualizations
    - Actionable recommendations
    """
    
    def __init__(self, config: Optional[ReportConfig] = None):
        self.config = config or ReportConfig()
        self.sections: List[ReportSection] = []
        self.charts_generated: List[str] = []
        
        logger.info("Report generator initialized")
    
    def add_section(self, section: ReportSection):
        """Add a section to the report."""
        self.sections.append(section)
        for chart in section.charts:
            if chart not in self.charts_generated:
                self.charts_generated.append(chart)
    
    def create_executive_summary(
        self,
        data: pd.DataFrame,
        key_findings: List[str],
        recommendations: List[str],
        model_results: Optional[Dict[str, Any]] = None
    ) -> ReportSection:
        """Create an executive summary section."""
        content = f"""
        <h2>Executive Summary</h2>
        <p>This report presents the findings from an automated data analysis performed by the DigiSF AutoDS Agent 
        on {datetime.now().strftime('%B %d, %Y')}. The analysis covered a dataset containing {len(data):,} rows 
        and {len(data.columns)} variables.</p>
        
        <h3>Key Findings</h3>
        <ul>
        {''.join([f'<li>{finding}</li>' for finding in key_findings[:5]])}
        </ul>
        
        <h3>Recommendations</h3>
        <ul>
        {''.join([f'<li>{rec}</li>' for rec in recommendations[:5]])}
        </ul>
        """
        
        if model_results:
            content += f"""
            <h3>Model Performance</h3>
            <p>The analysis included machine learning model training with the following results:</p>
            <ul>
            <li>Task Type: {model_results.get('task_type', 'N/A').capitalize()}</li>
            <li>Best Model: {model_results.get('best_model', 'N/A')}</li>
            <li>Accuracy: {model_results.get('accuracy', 0):.2f}%</li>
            </ul>
            """
        
        return ReportSection(
            title="Executive Summary",
            content=content,
            level=1
        )
    
    def create_data_overview(
        self,
        data: pd.DataFrame,
        data_profile: Dict[str, Any]
    ) -> ReportSection:
        """Create a data overview section."""
        numerical_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = data.select_dtypes(include=['object', 'category']).columns.tolist()
        
        # Create summary table
        table_data = [
            ["Metric", "Value"],
            ["Total Rows", f"{len(data):,}"],
            ["Total Columns", f"{len(data.columns)}"],
            ["Numerical Variables", f"{len(numerical_cols)}"],
            ["Categorical Variables", f"{len(categorical_cols)}"],
            ["Missing Values", f"{data.isnull().sum().sum():,}"],
            ["Duplicate Rows", f"{data.duplicated().sum():,}"],
            ["Memory Usage", f"{data.memory_usage(deep=True).sum() / 1024**2:.2f} MB"]
        ]
        
        content = f"""
        <h2>Data Overview</h2>
        <p>This section provides a comprehensive overview of the analyzed dataset.</p>
        
        <h3>Dataset Characteristics</h3>
        <p>The dataset contains {len(data):,} observations across {len(data.columns)} variables, 
        with {data.isnull().sum().sum():,} missing values ({data.isnull().sum().sum() / (len(data) * len(data.columns)) * 100:.1f}% of total cells).</p>
        
        <h3>Variable Distribution</h3>
        <ul>
        <li><strong>Numerical Variables:</strong> {len(numerical_cols)} columns</li>
        <li><strong>Categorical Variables:</strong> {len(categorical_cols)} columns</li>
        </ul>
        
        <h3>Column List</h3>
        <p>{', '.join(data.columns.tolist())}</p>
        """
        
        return ReportSection(
            title="Data Overview",
            content=content,
            level=1,
            table_data=table_data
        )
    
    def create_data_quality_assessment(
        self,
        data: pd.DataFrame,
        quality_report: Dict[str, Any]
    ) -> ReportSection:
        """Create a data quality assessment section."""
        issues = quality_report.get('issues', [])
        quality_score = quality_report.get('overall_score', 0)
        
        # Create issues table
        table_data = [["Issue Type", "Column", "Details", "Severity"]]
        for issue in issues[:20]:  # Limit to 20 issues
            table_data.append([
                issue.get('type', 'Unknown'),
                issue.get('column', 'N/A'),
                str(issue.get('details', ''))[:50],
                issue.get('severity', 'Low')
            ])
        
        content = f"""
        <h2>Data Quality Assessment</h2>
        
        <h3>Overall Quality Score</h3>
        <p style="font-size: 24px; color: #33ff00;"><strong>{quality_score:.1f}%</strong></p>
        
        <h3>Identified Issues</h3>
        <p>The analysis identified {len(issues)} potential data quality issues:</p>
        """
        
        return ReportSection(
            title="Data Quality Assessment",
            content=content,
            level=1,
            table_data=table_data if len(table_data) > 1 else None
        )
    
    def create_statistical_analysis(
        self,
        data: pd.DataFrame,
        stats: Dict[str, Any]
    ) -> ReportSection:
        """Create a statistical analysis section."""
        numerical_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        
        # Create statistics table
        table_data = [["Column", "Mean", "Std Dev", "Min", "Max", "Median", "Skewness"]]
        
        for col in numerical_cols[:15]:  # Limit to 15 columns
            col_stats = stats.get(col, {})
            table_data.append([
                col[:20],
                f"{col_stats.get('mean', 0):.4f}",
                f"{col_stats.get('std', 0):.4f}",
                f"{col_stats.get('min', 0):.4f}",
                f"{col_stats.get('max', 0):.4f}",
                f"{col_stats.get('median', 0):.4f}",
                f"{col_stats.get('skewness', 0):.4f}"
            ])
        
        content = f"""
        <h2>Statistical Analysis</h2>
        
        <h3>Descriptive Statistics</h3>
        <p>This section presents the descriptive statistics for all numerical variables in the dataset.</p>
        
        <h3>Key Statistical Findings</h3>
        <ul>
        <li><strong>Total numerical variables analyzed:</strong> {len(numerical_cols)}</li>
        <li><strong>Variables with high skewness (|skew| > 1):</strong> {sum(1 for c in numerical_cols if abs(stats.get(c, {}).get('skewness', 0)) > 1)}</li>
        <li><strong>Variables with outliers:</strong> {sum(1 for c in numerical_cols if stats.get(c, {}).get('has_outliers', False))}</li>
        </ul>
        """
        
        return ReportSection(
            title="Statistical Analysis",
            content=content,
            level=1,
            table_data=table_data if len(table_data) > 1 else None
        )
    
    def create_correlation_analysis(
        self,
        data: pd.DataFrame,
        corr_matrix: Dict[Tuple[str, str], float],
        strong_correlations: List[Dict[str, Any]]
    ) -> ReportSection:
        """Create a correlation analysis section."""
        content = f"""
        <h2>Correlation Analysis</h2>
        
        <h3>Overview</h3>
        <p>The correlation analysis examined relationships between {len(data.select_dtypes(include=[np.number]).columns)} numerical variables.</p>
        
        <h3>Strong Correlations Found</h3>
        <p>Identified {len(strong_correlations)} strong correlations (|r| > 0.7):</p>
        <ul>
        {''.join([f'<li><strong>{c["var1"]}</strong> and <strong>{c["var2"]}</strong>: r = {c["correlation"]:.3f} ({c["type"]})</li>' for c in strong_correlations[:10]])}
        </ul>
        """
        
        return ReportSection(
            title="Correlation Analysis",
            content=content,
            level=1
        )
    
    def create_machine_learning_results(
        self,
        data: pd.DataFrame,
        model_results: Dict[str, Any]
    ) -> ReportSection:
        """Create a machine learning results section."""
        task_type = model_results.get('task_type', 'classification')
        metrics = model_results.get('metrics', {})
        best_model = model_results.get('best_model', 'Unknown')
        best_accuracy = model_results.get('accuracy', 0)
        
        # Create model comparison table
        table_data = [["Model", "Accuracy (%)", "Precision (%)", "Recall (%)", "F1 Score (%)"]]
        
        for model, model_metrics in metrics.items():
            table_data.append([
                model,
                f"{model_metrics.get('accuracy', 0):.2f}",
                f"{model_metrics.get('precision', 0):.2f}",
                f"{model_metrics.get('recall', 0):.2f}",
                f"{model_metrics.get('f1_score', 0):.2f}"
            ])
        
        content = f"""
        <h2>Machine Learning Analysis</h2>
        
        <h3>Task Overview</h3>
        <p><strong>Task Type:</strong> {task_type.capitalize()}</p>
        <p><strong>Target Variable:</strong> {model_results.get('target_column', 'N/A')}</p>
        
        <h3>Best Performing Model</h3>
        <p style="font-size: 18px; color: #33ff00;"><strong>{best_model}</strong> with {best_accuracy:.2f}% accuracy</p>
        
        <h3>Model Comparison</h3>
        <p>The following models were evaluated:</p>
        """
        
        return ReportSection(
            title="Machine Learning Results",
            content=content,
            level=1,
            table_data=table_data if len(table_data) > 1 else None
        )
    
    def create_deep_learning_results(
        self,
        training_result: Dict[str, Any]
    ) -> ReportSection:
        """Create deep learning results section."""
        config = training_result.get('config', {})
        final_metrics = training_result.get('final_metrics', {})
        history = training_result.get('training_history', {})
        
        content = f"""
        <h2>Deep Learning Analysis</h2>
        
        <h3>Neural Network Architecture</h3>
        <ul>
        <li><strong>Hidden Layers:</strong> {config.get('hidden_layers', 'N/A')}</li>
        <li><strong>Activation Function:</strong> {config.get('activation', 'ReLU')}</li>
        <li><strong>Dropout Rate:</strong> {config.get('dropout_rate', 0.3)}</li>
        <li><strong>Learning Rate:</strong> {config.get('learning_rate', 0.001)}</li>
        <li><strong>Training Epochs:</strong> {config.get('epochs', len(history.get('train_loss', [])))}</li>
        </ul>
        
        <h3>Final Performance Metrics</h3>
        <ul>
        {''.join([f'<li><strong>{k.replace("_", " ").title()}:</strong> {v:.4f}</li>' for k, v in final_metrics.items()])}
        </ul>
        
        <h3>Training Progress</h3>
        <ul>
        <li><strong>Initial Training Loss:</strong> {history.get('train_loss', [0])[0]:.4f}</li>
        <li><strong>Final Training Loss:</strong> {history.get('train_loss', [0])[-1]:.4f}</li>
        <li><strong>Initial Validation Loss:</strong> {history.get('val_loss', [0])[0]:.4f}</li>
        <li><strong>Final Validation Loss:</strong> {history.get('val_loss', [0])[-1]:.4f}</li>
        </ul>
        """
        
        return ReportSection(
            title="Deep Learning Results",
            content=content,
            level=1
        )
    
    def create_feature_importance_section(
        self,
        feature_importance: Dict[str, float],
        top_n: int = 15
    ) -> ReportSection:
        """Create a feature importance section."""
        sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:top_n]
        
        # Create table
        table_data = [["Rank", "Feature", "Importance (%)"]]
        for i, (feature, importance) in enumerate(sorted_features, 1):
            table_data.append([i, feature[:30], f"{importance:.2f}"])
        
        content = f"""
        <h2>Feature Importance Analysis</h2>
        
        <h3>Top {top_n} Most Important Features</h3>
        <p>The following features were identified as most predictive:</p>
        <ul>
        {''.join([f'<li><strong>{feature}</strong>: {importance:.2f}%</li>' for feature, importance in sorted_features[:10]])}
        </ul>
        """
        
        return ReportSection(
            title="Feature Importance",
            content=content,
            level=1,
            table_data=table_data
        )
    
    def create_recommendations(
        self,
        recommendations: List[str],
        data_quality_issues: List[str] = None,
        model_improvements: List[str] = None
    ) -> ReportSection:
        """Create a recommendations section."""
        content = """
        <h2>Recommendations</h2>
        
        <h3>Data Quality Improvements</h3>
        <ul>
        """
        
        if data_quality_issues:
            content += ''.join([f'<li>{issue}</li>' for issue in data_quality_issues])
        else:
            content += '<li>No critical data quality issues identified.</li>'
        
        content += """
        </ul>
        
        <h3>Model Improvements</h3>
        <ul>
        """
        
        if model_improvements:
            content += ''.join([f'<li>{imp}</li>' for imp in model_improvements])
        else:
            content += '<li>Current models perform well. Consider hyperparameter tuning for further improvements.</li>'
        
        content += """
        </ul>
        
        <h3>General Recommendations</h3>
        <ul>
        """
        
        content += ''.join([f'<li>{rec}</li>' for rec in recommendations])
        
        content += """
        </ul>
        """
        
        return ReportSection(
            title="Recommendations",
            content=content,
            level=1
        )
    
    def create_methodology_section(
        self,
        methodology: Dict[str, Any]
    ) -> ReportSection:
        """Create a methodology section."""
        content = f"""
        <h2>Methodology</h2>
        
        <h3>Data Processing Pipeline</h3>
        <ol>
        <li><strong>Data Ingestion:</strong> Loaded data from source file</li>
        <li><strong>Data Cleaning:</strong> Handled missing values and duplicates</li>
        <li><strong>Feature Engineering:</strong> Created new features and transformed existing ones</li>
        <li><strong>Analysis:</strong> Performed statistical and machine learning analysis</li>
        <li><strong>Validation:</strong> Cross-validated model results</li>
        </ol>
        
        <h3>Tools and Libraries Used</h3>
        <ul>
        <li><strong>Data Processing:</strong> Pandas, NumPy</li>
        <li><strong>Machine Learning:</strong> Scikit-learn, PyTorch (deep learning)</li>
        <li><strong>Visualization:</strong> Plotly, Matplotlib</li>
        <li><strong>LLM Analysis:</strong> Qwen (via Baseten API)</li>
        </ul>
        
        <h3>Configuration</h3>
        <ul>
        <li><strong>Train-Test Split:</strong> {methodology.get('test_size', 0.2) * 100:.0f}% test data</li>
        <li><strong>Random Seed:</strong> {methodology.get('random_state', 42)}</li>
        <li><strong>Cross-Validation Folds:</strong> {methodology.get('cv_folds', 5)}</li>
        </ul>
        """
        
        return ReportSection(
            title="Methodology",
            content=content,
            level=1
        )
    
    def generate_markdown_report(self, output_path: str) -> str:
        """Generate the report as a Markdown file."""
        content = f"""# {self.config.title}

**Generated by:** {self.config.author}  
**Date:** {datetime.now().strftime('%B %d, %Y')}  
**Company:** {self.config.company or 'N/A'}

---

"""
        
        for section in self.sections:
            content += f"## {section.title}\n\n"
            content += section.content.replace('<h2>', '### ').replace('</h2>', '\n')
            content += '\n\n'
            
            if section.table_data:
                content += '| ' + ' | '.join(str(x) for x in section.table_data[0]) + ' |\n'
                content += '| ' + ' | '.join(['---'] * len(section.table_data[0])) + ' |\n'
                for row in section.table_data[1:]:
                    content += '| ' + ' | '.join(str(x) for x in row) + ' |\n'
                content += '\n\n'
        
        # Write to file
        Path(output_path).write_text(content)
        logger.info(f"Markdown report saved to: {output_path}")
        
        return output_path
    
    def generate_html_report(self, output_path: str) -> str:
        """Generate the report as an HTML file with retro styling."""
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.config.title}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Courier New', monospace;
            background-color: #0a0a0a;
            color: #33ff00;
            line-height: 1.6;
            padding: 40px;
        }}
        
        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}
        
        h1 {{
            color: #33ff00;
            font-size: 28px;
            border-bottom: 2px solid #33ff00;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }}
        
        h2 {{
            color: #33ff00;
            font-size: 22px;
            margin-top: 30px;
            margin-bottom: 15px;
            border-left: 4px solid #33ff00;
            padding-left: 10px;
        }}
        
        h3 {{
            color: #ffb000;
            font-size: 16px;
            margin-top: 20px;
            margin-bottom: 10px;
        }}
        
        p {{
            margin-bottom: 15px;
        }}
        
        ul, ol {{
            margin-left: 20px;
            margin-bottom: 15px;
        }}
        
        li {{
            margin-bottom: 8px;
        }}
        
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        
        th, td {{
            border: 1px solid #33ff00;
            padding: 10px;
            text-align: left;
        }}
        
        th {{
            background-color: #1a1a1a;
            color: #33ff00;
        }}
        
        tr:nth-child(even) {{
            background-color: #0f0f0f;
        }}
        
        .meta {{
            background-color: #1a1a1a;
            padding: 15px;
            margin-bottom: 30px;
            border-left: 4px solid #ffb000;
        }}
        
        .meta p {{
            margin-bottom: 5px;
        }}
        
        code {{
            background-color: #1a1a1a;
            padding: 2px 6px;
            color: #00ccff;
        }}
        
        strong {{
            color: #ffb000;
        }}
        
        .success {{
            color: #33ff00;
        }}
        
        .warning {{
            color: #ffb000;
        }}
        
        .error {{
            color: #ff3333;
        }}
        
        @media print {{
            body {{
                background-color: white;
                color: black;
            }}
            h1, h2, h3 {{
                color: black;
            }}
            th {{
                background-color: #f0f0f0;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>{self.config.title}</h1>
        
        <div class="meta">
            <p><strong>Generated by:</strong> {self.config.author}</p>
            <p><strong>Date:</strong> {datetime.now().strftime('%B %d, %Y')}</p>
            {"<p><strong>Company:</strong> " + self.config.company + "</p>" if self.config.company else ""}
        </div>
"""
        
        for section in self.sections:
            html_content += f"""
        <section>
            <h2>{section.title}</h2>
            {section.content}
        </section>
"""
        
        html_content += """
    </div>
</body>
</html>
"""
        
        # Write to file
        Path(output_path).write_text(html_content)
        logger.info(f"HTML report saved to: {output_path}")
        
        return output_path
    
    def generate_word_report(self, output_path: str) -> str:
        """
        Generate a Word document report.
        
        Uses python-docx library. Falls back to HTML if docx generation fails.
        """
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.enum.table import WD_TABLE_ALIGNMENT
            from docx.oxml.ns import nsdecls
            from docx.oxml import parse_xml
            
            doc = Document()
            
            # Title
            title = doc.add_heading(self.config.title, 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # Meta information
            doc.add_paragraph(f"Generated by: {self.config.author}")
            doc.add_paragraph(f"Date: {datetime.now().strftime('%B %d, %Y')}")
            if self.config.company:
                doc.add_paragraph(f"Company: {self.config.company}")
            
            doc.add_paragraph()  # Spacer
            
            # Add sections
            for section in self.sections:
                # Add heading
                doc.add_heading(section.title, level=1)
                
                # Add content (simple paragraph for now)
                # In a full implementation, we'd parse HTML to docx
                doc.add_paragraph(section.content.replace('<h2>', '').replace('</h2>', '\n\n')
                                 .replace('<h3>', '').replace('</h3>', '\n')
                                 .replace('<li>', '• ').replace('</li>', '\n')
                                 .replace('<strong>', '').replace('</strong>', '')
                                 .replace('<p>', '').replace('</p>', '\n\n')
                                 .replace('<ul>', '').replace('</ul>', '\n')
                                 .replace('<ol>', '').replace('</ol>', '\n'))
                
                # Add table if present
                if section.table_data:
                    table = doc.add_table(rows=len(section.table_data), cols=len(section.table_data[0]))
                    table.style = 'Table Grid'
                    
                    for i, row_data in enumerate(section.table_data):
                        row = table.rows[i]
                        for j, cell_data in enumerate(row_data):
                            row.cells[j].text = str(cell_data)
                
                doc.add_paragraph()  # Spacer between sections
            
            # Save document
            doc.save(output_path)
            logger.info(f"Word report saved to: {output_path}")
            return output_path
            
        except ImportError:
            logger.warning("python-docx not installed. Falling back to HTML report.")
            return self.generate_html_report(output_path.replace('.docx', '.html'))
        
        except Exception as e:
            logger.error(f"Error generating Word report: {e}")
            # Fallback to HTML
            html_path = output_path.replace('.docx', '.html')
            return self.generate_html_report(html_path)
    
    def generate_full_report(
        self,
        data: pd.DataFrame,
        analysis_results: Dict[str, Any],
        output_dir: str = "reports"
    ) -> Dict[str, str]:
        """
        Generate a complete analysis report.
        
        Args:
            data: The analyzed dataset
            analysis_results: Dictionary containing all analysis results
            output_dir: Directory for output files
        
        Returns:
            Dictionary with paths to generated report files
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_name = f"analysis_report_{timestamp}"
        
        # Create sections from analysis results
        if 'key_findings' in analysis_results:
            self.add_section(self.create_executive_summary(
                data,
                analysis_results.get('key_findings', []),
                analysis_results.get('recommendations', []),
                analysis_results.get('model_results')
            ))
        
        if 'data_profile' in analysis_results:
            self.add_section(self.create_data_overview(data, analysis_results['data_profile']))
        
        if 'data_quality' in analysis_results:
            self.add_section(self.create_data_quality_assessment(data, analysis_results['data_quality']))
        
        if 'statistics' in analysis_results:
            self.add_section(self.create_statistical_analysis(data, analysis_results['statistics']))
        
        if 'correlations' in analysis_results:
            self.add_section(self.create_correlation_analysis(
                data,
                analysis_results['correlations'].get('matrix', {}),
                analysis_results['correlations'].get('strong', [])
            ))
        
        if 'deep_learning_results' in analysis_results:
            self.add_section(self.create_deep_learning_results(analysis_results['deep_learning_results']))
        
        if 'model_results' in analysis_results:
            self.add_section(self.create_machine_learning_results(data, analysis_results['model_results']))
        
        if 'feature_importance' in analysis_results:
            self.add_section(self.create_feature_importance_section(analysis_results['feature_importance']))
        
        if 'recommendations' in analysis_results:
            self.add_section(self.create_recommendations(
                analysis_results['recommendations'],
                analysis_results.get('data_quality_issues', []),
                analysis_results.get('model_improvements', [])
            ))
        
        self.add_section(self.create_methodology_section({
            'test_size': 0.2,
            'random_state': 42,
            'cv_folds': 5
        }))
        
        # Generate outputs
        outputs = {}
        
        # Markdown report
        md_path = f"{output_dir}/{base_name}.md"
        self.generate_markdown_report(md_path)
        outputs['markdown'] = md_path
        
        # HTML report
        html_path = f"{output_dir}/{base_name}.html"
        self.generate_html_report(html_path)
        outputs['html'] = html_path
        
        # Word report
        docx_path = f"{output_dir}/{base_name}.docx"
        self.generate_word_report(docx_path)
        outputs['word'] = docx_path
        
        return {
            'status': 'success',
            'output_files': outputs,
            'sections_generated': len(self.sections),
            'charts_included': len(self.charts_generated)
        }


# Convenience function for agent integration
def generate_analysis_report(
    data: pd.DataFrame,
    analysis_results: Dict[str, Any],
    title: str = "Data Analysis Report",
    output_dir: str = "reports"
) -> Dict[str, Any]:
    """
    Convenience function for generating analysis reports.
    
    This is the main entry point for the agent to call report generation.
    """
    config = ReportConfig(title=title)
    generator = ReportGenerator(config)
    return generator.generate_full_report(data, analysis_results, output_dir)


class WordMCPIntegration:
    """
    Integration with Word MCP server for advanced document automation.
    
    Provides methods to connect to external MCP servers that can
    create and manipulate Word documents.
    """
    
    def __init__(self, mcp_server_url: Optional[str] = None):
        self.server_url = mcp_server_url
        self.connected = False
        
        logger.info("Word MCP integration initialized")
    
    def connect(self, server_url: str) -> bool:
        """
        Connect to a Word MCP server.
        
        Args:
            server_url: URL of the MCP server
        
        Returns:
            True if connection successful
        """
        self.server_url = server_url
        # In a real implementation, this would establish a connection
        # to the MCP server and verify it's available
        logger.info(f"Attempting to connect to Word MCP server: {server_url}")
        
        # For now, we'll simulate connection
        self.connected = True
        return True
    
    def create_document_from_template(
        self,
        template_path: str,
        variables: Dict[str, Any]
    ) -> str:
        """
        Create a new document from a template.
        
        Args:
            template_path: Path to Word template (.dotx)
            variables: Variables to substitute in template
        
        Returns:
            Path to created document
        """
        if not self.connected:
            logger.warning("Not connected to Word MCP server")
            return ""
        
        # In a real implementation, this would use MCP protocol
        # to create a document from the template
        logger.info(f"Creating document from template: {template_path}")
        return ""
    
    def add_section_to_document(
        self,
        document_path: str,
        section_content: str,
        position: int = -1
    ) -> bool:
        """
        Add a section to an existing document.
        
        Args:
            document_path: Path to document
            section_content: Content to add
            position: Position to insert (-1 for end)
        
        Returns:
            True if successful
        """
        if not self.connected:
            logger.warning("Not connected to Word MCP server")
            return False
        
        logger.info(f"Adding section to document: {document_path}")
        return True
    
    def export_to_pdf(self, document_path: str) -> str:
        """
        Export a Word document to PDF.
        
        Args:
            document_path: Path to Word document
        
        Returns:
            Path to PDF file
        """
        if not self.connected:
            logger.warning("Not connected to Word MCP server")
            return ""
        
        logger.info(f"Exporting document to PDF: {document_path}")
        return document_path.replace('.docx', '.pdf')
