"""
Analysis Orchestrator
=====================
Coordinates end-to-end automated analysis workflows.

Author: MiniMax Agent
Version: 1.0.0
"""

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from digisf_autods.storage import StorageManager
from digisf_autods.services import LLMCouncil, SessionManager
from digisf_autods.tools.eda_tools import EDATools
from digisf_autods.tools.ml_tools import MLTools
from digisf_autods.tools.deep_learning import DeepLearningTools
from digisf_autods.tools.visualization import RetroVisualizationTools
from digisf_autods.tools.report_gen import ReportGenerator

logger = logging.getLogger(__name__)


class AnalysisOrchestrator:
    """
    Orchestrates complete analysis workflows.
    
    Workflow stages:
    1. Data Loading & Validation
    2. Exploratory Data Analysis
    3. Feature Engineering
    4. Hypothesis Generation (LLM Council)
    5. Model Training (ML + DL)
    6. Evaluation & Visualization
    7. Report Generation
    """
    
    def __init__(
        self,
        storage: StorageManager,
        session_manager: SessionManager,
        llm_council: LLMCouncil
    ):
        """
        Initialize the orchestrator.
        
        Args:
            storage: Storage manager
            session_manager: Session manager
            llm_council: LLM council for hypothesis generation
        """
        self.storage = storage
        self.sessions = session_manager
        self.council = llm_council
        
        # Initialize tools
        self.eda = EDATools()
        self.ml = MLTools()
        self.dl = DeepLearningTools()
        self.viz = RetroVisualizationTools()
        self.report = ReportGenerator()
        
        logger.info("AnalysisOrchestrator initialized")
    
    def run_complete_analysis(
        self,
        session_id: str,
        dataset_id: str,
        target_column: Optional[str] = None,
        progress_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Run a complete analysis workflow on a dataset.
        
        Args:
            session_id: Session identifier
            dataset_id: Dataset to analyze
            target_column: Optional target column for prediction
            progress_callback: Optional progress callback function
        
        Returns:
            Complete analysis results
        """
        start_time = time.time()
        results = {
            'session_id': session_id,
            'dataset_id': dataset_id,
            'started_at': datetime.now().isoformat(),
            'stages': {},
            'final_results': {}
        }
        
        # Load dataset
        dataset = self.storage.datasets.get(dataset_id)
        if not dataset:
            raise ValueError(f"Dataset not found: {dataset_id}")
        
        df = self.storage.datasets.load_dataframe(dataset_id)
        if df is None:
            raise ValueError(f"Failed to load dataset: {dataset_id}")
        
        self.sessions.set_active_dataset(session_id, dataset_id)
        
        # Update progress
        if progress_callback:
            progress_callback(0, "Loading dataset...")
        
        # Log stage start
        self.storage.logs.log_analysis_step(
            session_id=session_id,
            step_name="data_loading",
            step_type="data_loading",
            status="started",
            input_data={'dataset_id': dataset_id, 'rows': len(df), 'cols': len(df.columns)}
        )
        
        # Stage 1: EDA
        if progress_callback:
            progress_callback(10, "Performing exploratory data analysis...")
        
        eda_results = self._run_eda(session_id, df, dataset)
        results['stages']['eda'] = eda_results
        
        # Log stage completion
        self.storage.logs.log_analysis_step(
            session_id=session_id,
            step_name="data_loading",
            step_type="data_loading",
            status="completed",
            output_data={'summary': eda_results.get('summary', {})},
            duration_ms=eda_results.get('duration_ms', 0)
        )
        
        # Stage 2: Feature Engineering
        if progress_callback:
            progress_callback(25, "Engineering features...")
        
        feature_results = self._run_feature_engineering(session_id, df)
        results['stages']['features'] = feature_results
        
        # Stage 3: LLM Council Hypothesis Generation
        if progress_callback:
            progress_callback(40, "Generating hypotheses...")
        
        hypothesis_results = self._run_hypothesis_generation(
            session_id, df, eda_results, dataset
        )
        results['stages']['hypotheses'] = hypothesis_results
        
        # Stage 4: ML Model Training
        if progress_callback:
            progress_callback(55, "Training machine learning models...")
        
        ml_results = self._run_ml_training(session_id, df, target_column)
        results['stages']['ml_training'] = ml_results
        
        # Stage 5: Deep Learning (if enough data)
        if progress_callback:
            progress_callback(70, "Training neural network...")
        
        dl_results = self._run_dl_training(session_id, df, target_column)
        results['stages']['dl_training'] = dl_results
        
        # Stage 6: Visualizations
        if progress_callback:
            progress_callback(85, "Generating visualizations...")
        
        viz_results = self._run_visualization(session_id, df, ml_results, dl_results)
        results['stages']['visualizations'] = viz_results
        
        # Stage 7: Report Generation
        if progress_callback:
            progress_callback(95, "Generating report...")
        
        report_results = self._run_report_generation(
            session_id, df, eda_results, ml_results, dl_results, hypothesis_results
        )
        results['stages']['report'] = report_results
        
        # Finalize results
        results['completed_at'] = datetime.now().isoformat()
        results['duration_ms'] = (time.time() - start_time) * 1000
        results['final_results'] = {
            'best_model': ml_results.get('best_model', dl_results.get('best_model')),
            'best_accuracy': max(
                ml_results.get('accuracy', 0),
                dl_results.get('accuracy', 0)
            ),
            'top_insights': hypothesis_results.get('hypotheses', [])[:3],
            'feature_importance': ml_results.get('feature_importance', {})
        }
        
        # Log overall completion
        self.storage.logs.log_analysis_step(
            session_id=session_id,
            step_name="complete_analysis",
            step_type="orchestration",
            status="completed",
            output_data=results['final_results'],
            duration_ms=results['duration_ms']
        )
        
        if progress_callback:
            progress_callback(100, "Analysis complete!")
        
        logger.info(f"Completed analysis for {dataset_id} in {results['duration_ms']:.0f}ms")
        return results
    
    def _run_eda(
        self,
        session_id: str,
        df: pd.DataFrame,
        dataset: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run exploratory data analysis."""
        start_time = time.time()
        
        summary = self.eda.get_data_overview(df)
        summary['dataset_name'] = dataset.get('name', 'unknown')
        
        # Get data quality assessment
        quality = self.eda.assess_data_quality(df)
        
        # Generate initial statistics
        stats = self.eda.generate_descriptive_statistics(df)
        
        # Detect anomalies
        anomalies = self.eda.detect_anomalies(df)
        
        duration_ms = (time.time() - start_time) * 1000
        
        # Store insights
        self.storage.vector.add_insight(
            session_id=session_id,
            insight_type="eda_summary",
            title=f"EDA for {dataset.get('name', 'dataset')}",
            description=summary.get('summary', ''),
            supporting_data={
                'rows': summary.get('rows'),
                'columns': summary.get('columns'),
                'quality_score': quality.get('overall_score')
            },
            confidence=0.95
        )
        
        return {
            'summary': summary,
            'quality': quality,
            'statistics': stats,
            'anomalies': anomalies,
            'duration_ms': duration_ms
        }
    
    def _run_feature_engineering(
        self,
        session_id: str,
        df: pd.DataFrame
    ) -> Dict[str, Any]:
        """Run feature engineering."""
        # Get correlations
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        correlations = {}
        
        if len(numeric_cols) > 1:
            for col1 in numeric_cols[:10]:  # Top 10 numeric columns
                correlations[col1] = {}
                for col2 in numeric_cols[:10]:
                    if col1 != col2:
                        correlations[col1][col2] = float(df[col1].corr(df[col2]))
        
        # Store correlation analysis insight
        self.storage.vector.add_insight(
            session_id=session_id,
            insight_type="feature_correlations",
            title="Feature Correlation Analysis",
            description="Analyzed correlations between numeric features",
            supporting_data={'num_features': len(numeric_cols)},
            confidence=0.9
        )
        
        return {
            'correlations': correlations,
            'numeric_features': numeric_cols,
            'feature_count': len(df.columns)
        }
    
    def _run_hypothesis_generation(
        self,
        session_id: str,
        df: pd.DataFrame,
        eda_results: Dict[str, Any],
        dataset: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Run LLM council for hypothesis generation."""
        dataset_summary = {
            'rows': len(df),
            'columns': len(df.columns),
            'numeric_columns': df.select_dtypes(include=['number']).columns.tolist()[:10],
            'missing_percentage': eda_results.get('quality', {}).get('missing_values', {}).get('total_percentage', 0)
        }
        
        data_context = f"""Analyzing {dataset.get('name', 'dataset')} with {len(df)} rows and {len(df.columns)} columns.
Target: {dataset.get('name', 'dataset')}
Key findings: {eda_results.get('summary', {}).get('summary', '')[:500]}"""
        
        council_response = self.council.generate_hypotheses(
            session_id=session_id,
            dataset_summary=dataset_summary,
            data_context=data_context,
            num_hypotheses=5
        )
        
        # Log model output
        self.storage.logs.log_llm_call(
            session_id=session_id,
            model_id='council',
            provider='multi',
            prompt=data_context,
            response=str(council_response.hypotheses),
            duration_ms=council_response.duration_ms,
            metadata={'action': 'hypothesis_generation', 'models': council_response.models_used}
        )
        
        return {
            'hypotheses': [h.__dict__ for h in council_response.hypotheses],
            'consensus': council_response.consensus,
            'models_used': council_response.models_used,
            'duration_ms': council_response.duration_ms
        }
    
    def _run_ml_training(
        self,
        session_id: str,
        df: pd.DataFrame,
        target_column: Optional[str]
    ) -> Dict[str, Any]:
        """Run classical ML training."""
        if target_column is None:
            # Auto-select target
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                target_column = numeric_cols[-1]  # Last numeric column
        
        if target_column is None or target_column not in df.columns:
            return {'status': 'skipped', 'reason': 'No valid target column'}
        
        # Prepare features
        feature_cols = [c for c in df.columns if c != target_column and df[c].dtype in ['int64', 'float64']]
        
        if len(feature_cols) < 2:
            return {'status': 'skipped', 'reason': 'Insufficient features'}
        
        try:
            X = df[feature_cols].fillna(df[feature_cols].median())
            y = df[target_column]
            
            # Train multiple models
            models = ['random_forest', 'gradient_boosting']
            results = {}
            
            for model_type in models:
                result = self.ml.run_ml_pipeline(
                    data=X,
                    target=y,
                    task_type='classification' if y.nunique() < 20 else 'regression',
                    model_type=model_type,
                    test_size=0.2
                )
                results[model_type] = result
            
            # Find best model
            best_model = max(results.keys(), key=lambda k: results[k].get('accuracy', 0))
            best_result = results[best_model]
            
            # Log model output
            self.storage.logs.log_model_output(
                session_id=session_id,
                model_name=best_model,
                model_type='classical_ml',
                metrics={'accuracy': best_result.get('accuracy', 0)},
                feature_importance=best_result.get('feature_importance', {}),
                training_time_ms=best_result.get('training_time_ms', 0),
                metadata={'target_column': target_column}
            )
            
            return {
                'status': 'completed',
                'best_model': best_model,
                'accuracy': best_result.get('accuracy', 0),
                'feature_importance': best_result.get('feature_importance', {}),
                'results': results,
                'target_column': target_column
            }
            
        except Exception as e:
            logger.error(f"ML training failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def _run_dl_training(
        self,
        session_id: str,
        df: pd.DataFrame,
        target_column: Optional[str]
    ) -> Dict[str, Any]:
        """Run deep learning training."""
        if target_column is None:
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                target_column = numeric_cols[-1]
        
        if target_column is None or target_column not in df.columns:
            return {'status': 'skipped', 'reason': 'No valid target column'}
        
        feature_cols = [c for c in df.columns if c != target_column and df[c].dtype in ['int64', 'float64']]
        
        if len(feature_cols) < 2 or len(df) < 100:
            return {'status': 'skipped', 'reason': 'Insufficient data for DL'}
        
        try:
            X = df[feature_cols].fillna(df[feature_cols].median()).values
            y = (df[target_column] >= df[target_column].median()).astype(int).values
            
            # Train neural network
            config = {
                'hidden_layers': [64, 32],
                'activation': 'relu',
                'dropout': 0.3,
                'learning_rate': 0.001,
                'epochs': 30,
                'batch_size': 64
            }
            
            result = self.dl.train_neural_network(
                X, y, config=config
            )
            
            # Log model output
            self.storage.logs.log_model_output(
                session_id=session_id,
                model_name='neural_network',
                model_type='deep_learning',
                metrics={'accuracy': result.get('accuracy', 0)},
                training_time_ms=result.get('training_time', 0),
                metadata={'architecture': str(config['hidden_layers'])}
            )
            
            return {
                'status': 'completed',
                'best_model': 'neural_network',
                'accuracy': result.get('accuracy', 0),
                'training_time': result.get('training_time', 0),
                'loss': result.get('final_loss', 0),
                'config': config
            }
            
        except Exception as e:
            logger.error(f"DL training failed: {e}")
            return {'status': 'failed', 'error': str(e)}
    
    def _run_visualization(
        self,
        session_id: str,
        df: pd.DataFrame,
        ml_results: Dict[str, Any],
        dl_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate visualizations."""
        visualizations = []
        
        try:
            # Correlation heatmap
            heatmap = self.viz.create_correlation_heatmap(df)
            visualizations.append({
                'type': 'correlation_heatmap',
                'path': heatmap.get('file_path')
            })
            
            # Feature importance chart
            if ml_results.get('feature_importance'):
                importance = self.viz.create_feature_importance_chart(
                    ml_results['feature_importance']
                )
                visualizations.append({
                    'type': 'feature_importance',
                    'path': importance.get('file_path')
                })
            
        except Exception as e:
            logger.error(f"Visualization failed: {e}")
        
        return {
            'visualizations': visualizations,
            'count': len(visualizations)
        }
    
    def _run_report_generation(
        self,
        session_id: str,
        df: pd.DataFrame,
        eda_results: Dict[str, Any],
        ml_results: Dict[str, Any],
        dl_results: Dict[str, Any],
        hypothesis_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate analysis report."""
        try:
            report = self.report.generate_full_report(
                data=df,
                eda_results=eda_results,
                ml_results=ml_results,
                dl_results=dl_results,
                title=f"Analysis Report - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )
            
            return {
                'status': 'completed',
                'report_path': report.get('file_path'),
                'formats': list(report.keys())
            }
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            return {'status': 'failed', 'error': str(e)}
