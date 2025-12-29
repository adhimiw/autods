"""
Machine Learning Tools for DIGISF-AutoDS.

This module provides comprehensive ML model training, comparison,
and evaluation capabilities with visualizations.
"""

import logging
import json
from typing import Any, Dict, List, Optional, Tuple, Union
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd

from sklearn.model_selection import (
    train_test_split,
    cross_val_score,
    StratifiedKFold,
    learning_curve,
    validation_curve
)
from sklearn.preprocessing import (
    StandardScaler,
    LabelEncoder,
    OneHotEncoder
)
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    roc_curve,
    confusion_matrix,
    classification_report,
    mean_squared_error,
    mean_absolute_error,
    r2_score
)
from sklearn.linear_model import (
    LogisticRegression,
    LinearRegression,
    Ridge,
    Lasso,
    ElasticNet
)
from sklearn.ensemble import (
    RandomForestClassifier,
    RandomForestRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    AdaBoostClassifier,
    AdaBoostRegressor
)
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.svm import SVC, SVR
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.naive_bayes import GaussianNB
from sklearn.neural_network import MLPClassifier, MLPRegressor

from .chart_generator import ChartGenerator, get_chart_generator

logger = logging.getLogger(__name__)


class MLTools:
    """
    Comprehensive ML Tools for Model Training and Evaluation.

    Provides functions for:
    - Automated model training
    - Model comparison with visualizations
    - Cross-validation
    - Hyperparameter analysis
    - Model evaluation metrics
    - Learning curve analysis
    """

    # Classification models
    CLASSIFICATION_MODELS = {
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=100, random_state=42),
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "K-Nearest Neighbors": KNeighborsClassifier(n_neighbors=5),
        "Naive Bayes": GaussianNB(),
        "SVM": SVC(probability=True, random_state=42),
        "AdaBoost": AdaBoostClassifier(n_estimators=100, random_state=42)
    }

    # Regression models
    REGRESSION_MODELS = {
        "Random Forest": RandomForestRegressor(n_estimators=100, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=100, random_state=42),
        "Linear Regression": LinearRegression(),
        "Ridge Regression": Ridge(alpha=1.0),
        "Lasso Regression": Lasso(alpha=0.1),
        "Decision Tree": DecisionTreeRegressor(random_state=42),
        "K-Nearest Neighbors": KNeighborsRegressor(n_neighbors=5),
        "SVR": SVR(),
        "AdaBoost": AdaBoostRegressor(n_estimators=100, random_state=42)
    }

    def __init__(self, chart_generator: Optional[ChartGenerator] = None):
        """
        Initialize ML tools.

        Args:
            chart_generator: ChartGenerator instance (uses global if not provided)
        """
        self.chart_gen = chart_generator or get_chart_generator()
        self.charts_generated = []

    def determine_task_type(self, y: pd.Series) -> str:
        """
        Determine if the task is classification or regression.

        Args:
            y: Target variable

        Returns:
            "classification" or "regression"
        """
        if y.dtype == "object" or y.dtype.name == "category":
            return "classification"

        unique_count = y.nunique()

        if unique_count <= 10:
            return "classification"

        if unique_count <= 20 and y.dtype in [int, np.int32, np.int64]:
            return "classification"

        return "regression"

    def prepare_data(
        self,
        df: pd.DataFrame,
        target_column: str,
        test_size: float = 0.2,
        random_state: int = 42
    ) -> Dict[str, Any]:
        """
        Prepare data for machine learning.

        Args:
            df: Input DataFrame
            target_column: Name of the target column
            test_size: Proportion for test set
            random_state: Random seed

        Returns:
            Dictionary with prepared data and metadata
        """
        # Separate features and target
        X = df.drop(columns=[target_column])
        y = df[target_column]

        # Handle categorical variables
        categorical_cols = X.select_dtypes(include=["object", "category"]).columns.tolist()
        numerical_cols = X.select_dtypes(include=[np.number]).columns.tolist()

        # Encode target if categorical
        target_encoder = None
        if y.dtype == "object" or y.dtype.name == "category":
            target_encoder = LabelEncoder()
            y = pd.Series(target_encoder.fit_transform(y))

        # One-hot encode categorical features
        if categorical_cols:
            X = pd.get_dummies(X, columns=categorical_cols, drop_first=True)

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = pd.DataFrame(
            scaler.fit_transform(X_train),
            columns=X_train.columns,
            index=X_train.index
        )
        X_test_scaled = pd.DataFrame(
            scaler.transform(X_test),
            columns=X_test.columns,
            index=X_test.index
        )

        return {
            "X_train": X_train,
            "X_test": X_test,
            "y_train": y_train,
            "y_test": y_test,
            "X_train_scaled": X_train_scaled,
            "X_test_scaled": X_test_scaled,
            "feature_names": X.columns.tolist(),
            "n_features": len(X.columns),
            "n_samples_train": len(X_train),
            "n_samples_test": len(X_test),
            "target_encoder": target_encoder,
            "scaler": scaler,
            "task_type": self.determine_task_type(df[target_column])
        }

    def train_models(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        task_type: str,
        models: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Train multiple models.

        Args:
            X_train: Training features
            y_train: Training target
            task_type: "classification" or "regression"
            models: Dictionary of models (uses defaults if not provided)

        Returns:
            Dictionary with trained models and metadata
        """
        if models is None:
            models = self.CLASSIFICATION_MODELS if task_type == "classification" else self.REGRESSION_MODELS

        trained_models = {}
        training_info = {}

        for name, model in models.items():
            try:
                model_instance = model.__class__(**model.get_params())
                model_instance.fit(X_train, y_train)

                trained_models[name] = model_instance
                training_info[name] = {
                    "status": "success",
                    "parameters": model.get_params()
                }

            except Exception as e:
                logger.error(f"Error training {name}: {e}")
                training_info[name] = {
                    "status": "failed",
                    "error": str(e)
                }

        return {
            "models": trained_models,
            "training_info": training_info,
            "task_type": task_type
        }

    def evaluate_models(
        self,
        models: Dict[str, Any],
        X_test: pd.DataFrame,
        y_test: pd.Series,
        task_type: str
    ) -> Dict[str, Any]:
        """
        Evaluate multiple models.

        Args:
            models: Dictionary of trained models
            X_test: Test features
            y_test: Test target
            task_type: "classification" or "regression"

        Returns:
            Dictionary with evaluation results
        """
        results = {}

        for name, model in models.items():
            try:
                y_pred = model.predict(X_test)

                if task_type == "classification":
                    metrics = self._get_classification_metrics(y_test, y_pred, y_pred)
                else:
                    metrics = self._get_regression_metrics(y_test, y_pred)

                results[name] = {
                    "predictions": y_pred,
                    "metrics": metrics
                }

            except Exception as e:
                logger.error(f"Error evaluating {name}: {e}")
                results[name] = {
                    "error": str(e)
                }

        return results

    def _get_classification_metrics(
        self,
        y_true: pd.Series,
        y_pred: np.ndarray,
        y_pred_proba: Optional[np.ndarray] = None
    ) -> Dict[str, float]:
        """Calculate classification metrics."""
        metrics = {
            "accuracy": float(accuracy_score(y_true, y_pred)),
            "precision": float(precision_score(y_true, y_pred, average="weighted", zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, average="weighted", zero_division=0)),
            "f1_score": float(f1_score(y_true, y_pred, average="weighted", zero_division=0))
        }

        # ROC-AUC for binary classification
        if y_pred_proba is not None and len(np.unique(y_true)) == 2:
            try:
                metrics["roc_auc"] = float(roc_auc_score(y_true, y_pred_proba[:, 1] if len(y_pred_proba.shape) > 1 else y_pred_proba))
            except:
                pass

        return metrics

    def _get_regression_metrics(
        self,
        y_true: pd.Series,
        y_pred: np.ndarray
    ) -> Dict[str, float]:
        """Calculate regression metrics."""
        return {
            "mse": float(mean_squared_error(y_true, y_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
            "mae": float(mean_absolute_error(y_true, y_pred)),
            "r2_score": float(r2_score(y_true, y_pred))
        }

    def cross_validate_models(
        self,
        models: Dict[str, Any],
        X: pd.DataFrame,
        y: pd.Series,
        task_type: str,
        cv_folds: int = 5
    ) -> Dict[str, Any]:
        """
        Perform cross-validation on models.

        Args:
            models: Dictionary of models
            X: Features
            y: Target
            task_type: "classification" or "regression"
            cv_folds: Number of CV folds

        Returns:
            Cross-validation results
        """
        cv_results = {}

        # Use stratified k-fold for classification
        if task_type == "classification" and len(np.unique(y)) > 1:
            cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
            scoring = "f1_weighted"
        else:
            cv = cv_folds
            scoring = "r2"

        for name, model in models.items():
            try:
                model_instance = model.__class__(**model.get_params())
                scores = cross_val_score(model_instance, X, y, cv=cv, scoring=scoring)

                cv_results[name] = {
                    "mean_score": float(np.mean(scores)),
                    "std_score": float(np.std(scores)),
                    "all_scores": scores.tolist(),
                    "cv_folds": cv_folds
                }

            except Exception as e:
                logger.error(f"Error in cross-validation for {name}: {e}")
                cv_results[name] = {"error": str(e)}

        return cv_results

    def generate_model_comparison_charts(
        self,
        evaluation_results: Dict[str, Any],
        task_type: str
    ) -> Dict[str, str]:
        """
        Generate model comparison visualization charts.

        Args:
            evaluation_results: Model evaluation results
            task_type: "classification" or "regression"

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}

        # Extract model names and metrics
        model_names = []
        metrics_dict = {}

        for name, result in evaluation_results.items():
            if "error" in result:
                continue
            model_names.append(name)
            for metric, value in result["metrics"].items():
                if metric not in metrics_dict:
                    metrics_dict[metric] = []
                metrics_dict[metric].append(value)

        if len(model_names) == 0:
            return charts

        # Model comparison bar chart
        if task_type == "classification" and len(metrics_dict) > 0:
            file_path, base64_str = self.chart_gen.create_model_comparison_chart(
                model_names=model_names,
                metrics=metrics_dict,
                title="Classification Models Comparison"
            )
            charts["model_comparison"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        # Accuracy/R2 comparison
        if task_type == "classification":
            accuracy_dict = {
                name: evaluation_results[name]["metrics"]["accuracy"]
                for name in model_names
            }
        else:
            r2_dict = {
                name: evaluation_results[name]["metrics"]["r2_score"]
                for name in model_names
            }
            accuracy_dict = r2_dict

        file_path, base64_str = self.chart_gen.create_bar_chart(
            data=accuracy_dict,
            title=f"{'Accuracy' if task_type == 'classification' else 'R² Score'} by Model",
            xlabel="Model",
            ylabel="Score"
        )
        charts["accuracy_comparison"] = {"path": file_path, "base64": base64_str}
        self.charts_generated.append(file_path)

        return charts

    def generate_confusion_matrix_chart(
        self,
        y_true: pd.Series,
        y_pred: np.ndarray,
        labels: Optional[List[str]] = None
    ) -> Dict[str, str]:
        """
        Generate confusion matrix visualization.

        Args:
            y_true: True labels
            y_pred: Predicted labels
            labels: Class labels

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}

        try:
            cm = confusion_matrix(y_true, y_pred)
            class_labels = labels if labels else [str(i) for i in range(cm.shape[0])]

            file_path, base64_str = self.chart_gen.create_confusion_matrix_chart(
                cm=cm,
                labels=class_labels,
                title="Confusion Matrix"
            )
            charts["confusion_matrix"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        except Exception as e:
            logger.error(f"Error generating confusion matrix: {e}")

        return charts

    def generate_roc_curves(
        self,
        models: Dict[str, Any],
        X_test: pd.DataFrame,
        y_test: pd.Series,
        task_type: str
    ) -> Dict[str, str]:
        """
        Generate ROC curves for classification models.

        Args:
            models: Trained models
            X_test: Test features
            y_test: Test target
            task_type: "classification" or "regression"

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}

        if task_type != "classification":
            return charts

        fpr_dict = {}
        tpr_dict = {}
        auc_dict = {}

        for name, model in models.items():
            try:
                if hasattr(model, "predict_proba"):
                    y_proba = model.predict_proba(X_test)[:, 1]
                    fpr, tpr, _ = roc_curve(y_test, y_proba)
                    auc = roc_auc_score(y_test, y_proba)

                    fpr_dict[name] = fpr
                    tpr_dict[name] = tpr
                    auc_dict[name] = auc

            except Exception as e:
                logger.error(f"Error generating ROC curve for {name}: {e}")

        if len(fpr_dict) > 0:
            file_path, base64_str = self.chart_gen.create_roc_curve(
                fpr_dict=fpr_dict,
                tpr_dict=tpr_dict,
                auc_dict=auc_dict,
                title="ROC Curves Comparison"
            )
            charts["roc_curves"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        return charts

    def get_feature_importance(
        self,
        model: Any,
        feature_names: List[str]
    ) -> Dict[str, float]:
        """
        Extract feature importance from models.

        Args:
            model: Trained model
            feature_names: List of feature names

        Returns:
            Dictionary with feature importance scores
        """
        importance = None

        if hasattr(model, "feature_importances_"):
            importance = model.feature_importances_
        elif hasattr(model, "coef_"):
            importance = np.abs(model.coef_)

        if importance is not None:
            return dict(zip(feature_names, importance.tolist()))

        return {}

    def generate_feature_importance_chart(
        self,
        importance_dict: Dict[str, float],
        title: str = "Feature Importance"
    ) -> Dict[str, str]:
        """
        Generate feature importance visualization.

        Args:
            importance_dict: Feature importance scores
            title: Chart title

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}

        if len(importance_dict) > 0:
            file_path, base64_str = self.chart_gen.create_feature_importance_chart(
                feature_names=list(importance_dict.keys()),
                importance_scores=list(importance_dict.values()),
                title=title
            )
            charts["feature_importance"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        return charts

    def run_full_ml_pipeline(
        self,
        df: pd.DataFrame,
        target_column: str,
        dataset_name: str = "Dataset"
    ) -> Dict[str, Any]:
        """
        Run complete ML pipeline: from data to model comparison.

        Args:
            df: Input DataFrame
            target_column: Name of the target column
            dataset_name: Name for the report

        Returns:
            Complete ML pipeline results
        """
        self.charts_generated = []
        timestamp = datetime.now().isoformat()

        # Prepare data
        prepared_data = self.prepare_data(df, target_column)

        # Train models
        training_results = self.train_models(
            prepared_data["X_train_scaled"],
            prepared_data["y_train"],
            prepared_data["task_type"]
        )

        # Evaluate models
        evaluation_results = self.evaluate_models(
            training_results["models"],
            prepared_data["X_test_scaled"],
            prepared_data["y_test"],
            prepared_data["task_type"]
        )

        # Cross-validation
        cv_results = self.cross_validate_models(
            training_results["models"],
            prepared_data["X_train_scaled"],
            prepared_data["y_train"],
            prepared_data["task_type"]
        )

        # Generate charts
        charts = {}
        charts.update(self.generate_model_comparison_charts(
            evaluation_results, prepared_data["task_type"]))

        if prepared_data["task_type"] == "classification":
            # Get best model predictions
            best_model_name = max(
                [name for name in evaluation_results if "error" not in evaluation_results[name]],
                key=lambda x: evaluation_results[x]["metrics"]["accuracy"]
            )
            y_pred = evaluation_results[best_model_name]["predictions"]

            charts.update(self.generate_confusion_matrix_chart(
                prepared_data["y_test"], y_pred))

            charts.update(self.generate_roc_curves(
                training_results["models"],
                prepared_data["X_test_scaled"],
                prepared_data["y_test"],
                prepared_data["task_type"]
            ))

        # Get feature importance from best model
        if len(training_results["models"]) > 0:
            best_model = list(training_results["models"].values())[0]
            importance = self.get_feature_importance(
                best_model, prepared_data["feature_names"])
            charts.update(self.generate_feature_importance_chart(importance))

        # Find best model
        best_model_info = self._find_best_model(evaluation_results, cv_results)

        return {
            "metadata": {
                "dataset_name": dataset_name,
                "target_column": target_column,
                "generated_at": timestamp,
                "task_type": prepared_data["task_type"]
            },
            "data_preparation": {
                "n_features": prepared_data["n_features"],
                "n_samples_train": prepared_data["n_samples_train"],
                "n_samples_test": prepared_data["n_samples_test"],
                "feature_names": prepared_data["feature_names"]
            },
            "training_results": {
                name: {
                    "status": info["status"],
                    "parameters": info.get("parameters", {})
                }
                for name, info in training_results["training_info"].items()
            },
            "evaluation_results": {
                name: {
                    "metrics": result.get("metrics", {}),
                    "status": "success" if "error" not in result else "failed"
                }
                for name, result in evaluation_results.items()
            },
            "cross_validation_results": cv_results,
            "best_model": best_model_info,
            "charts": charts,
            "summary": {
                "total_charts_generated": len(self.charts_generated),
                "chart_paths": self.charts_generated
            }
        }

    def _find_best_model(
        self,
        evaluation_results: Dict[str, Any],
        cv_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Find the best performing model."""
        best_model = None
        best_score = -float("inf")

        for name, result in evaluation_results.items():
            if "error" in result:
                continue

            if "accuracy" in result["metrics"]:
                score = result["metrics"]["accuracy"]
            elif "r2_score" in result["metrics"]:
                score = result["metrics"]["r2_score"]
            else:
                continue

            if score > best_score:
                best_score = score
                best_model = name

        if best_model is None:
            return {"name": None, "score": None}

        return {
            "name": best_model,
            "score": best_score,
            "cv_score": cv_results.get(best_model, {}).get("mean_score"),
            "evaluation_metrics": evaluation_results.get(best_model, {}).get("metrics", {})
        }


def run_full_ml_pipeline(df: pd.DataFrame, target_column: str, dataset_name: str = "Dataset") -> Dict[str, Any]:
    """
    Convenience function to run complete ML pipeline.

    Args:
        df: Input DataFrame
        target_column: Name of the target column
        dataset_name: Name for the report

    Returns:
        Complete ML pipeline results
    """
    ml_tools = MLTools()
    return ml_tools.run_full_ml_pipeline(df, target_column, dataset_name)
