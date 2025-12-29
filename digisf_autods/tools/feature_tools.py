"""
Feature Engineering Tools for DIGISF-AutoDS.

This module provides comprehensive feature engineering capabilities
including feature selection, extraction, and transformation with
visualizations.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple, Set
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.feature_selection import (
    SelectKBest,
    f_classif,
    f_regression,
    mutual_info_classif,
    mutual_info_regression,
    RFE,
    SelectFromModel
)
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import (
    PolynomialFeatures,
    StandardScaler,
    MinMaxScaler,
    RobustScaler
)

from .chart_generator import ChartGenerator, get_chart_generator

logger = logging.getLogger(__name__)


class FeatureEngineeringTools:
    """
    Comprehensive Feature Engineering Tools.

    Provides functions for:
    - Feature importance analysis
    - Feature selection
    - PCA and dimensionality reduction
    - Feature creation suggestions
    - Feature transformation
    """

    def __init__(self, chart_generator: Optional[ChartGenerator] = None):
        """
        Initialize feature engineering tools.

        Args:
            chart_generator: ChartGenerator instance (uses global if not provided)
        """
        self.chart_gen = chart_generator or get_chart_generator()
        self.charts_generated = []

    def calculate_feature_importance(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        task_type: str = "classification"
    ) -> Dict[str, Any]:
        """
        Calculate feature importance using multiple methods.

        Args:
            X: Features DataFrame
            y: Target variable
            task_type: "classification" or "regression"

        Returns:
            Dictionary with feature importance scores from multiple methods
        """
        feature_names = X.columns.tolist()
        results = {}

        # Encode categorical columns for analysis
        X_encoded = X.copy()
        categorical_cols = X.select_dtypes(include=["object", "category"]).columns
        for col in categorical_cols:
            le = LabelEncoder()
            X_encoded[col] = le.fit_transform(X_encoded[col].astype(str))

        # Fill NaN values with median for numerical columns
        numerical_cols = X_encoded.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            if X_encoded[col].isnull().any():
                X_encoded[col].fillna(X_encoded[col].median(), inplace=True)

        # Method 1: Correlation with target
        correlations = {}
        for col in feature_names:
            if col in numerical_cols:
                corr = np.corrcoef(X_encoded[col], y)[0, 1]
                if not np.isnan(corr):
                    correlations[col] = abs(corr)

        results["correlation"] = correlations

        # Method 2: Statistical tests
        if task_type == "classification":
            f_selector = SelectKBest(f_classif, k="all")
            f_selector.fit(X_encoded, y)
            f_scores = dict(zip(feature_names, f_selector.scores_))

            mi_selector = SelectKBest(mutual_info_classif, k="all")
            mi_selector.fit(X_encoded, y)
            mi_scores = dict(zip(feature_names, mi_selector.scores_))
        else:
            f_selector = SelectKBest(f_regression, k="all")
            f_selector.fit(X_encoded, y)
            f_scores = dict(zip(feature_names, f_selector.scores_))

            mi_selector = SelectKBest(mutual_info_regression, k="all")
            mi_selector.fit(X_encoded, y)
            mi_scores = dict(zip(feature_names, mi_selector.scores_))

        results["f_statistic"] = f_scores
        results["mutual_info"] = mi_scores

        # Method 3: Tree-based importance
        if task_type == "classification":
            rf = RandomForestClassifier(n_estimators=100, random_state=42)
        else:
            rf = RandomForestRegressor(n_estimators=100, random_state=42)

        rf.fit(X_encoded, y)
        tree_importance = dict(zip(feature_names, rf.feature_importances_))
        results["tree_based"] = tree_importance

        # Combined ranking
        results["combined_ranking"] = self._combine_rankings(results, feature_names)

        return results

    def _combine_rankings(
        self,
        results: Dict[str, Dict],
        feature_names: List[str]
    ) -> List[Dict[str, Any]]:
        """Combine multiple importance rankings into a single score."""
        rankings = {}

        for feature in feature_names:
            ranks = []
            for method, scores in results.items():
                if feature in scores:
                    sorted_features = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
                    rank = sorted_features.index(feature) + 1
                    ranks.append(rank)

            if ranks:
                rankings[feature] = {
                    "avg_rank": np.mean(ranks),
                    "methods_ranked": len(ranks)
                }

        # Sort by average rank
        sorted_features = sorted(
            rankings.items(),
            key=lambda x: x[1]["avg_rank"]
        )

        return [
            {
                "feature": feat,
                "avg_rank": info["avg_rank"],
                "methods_ranked": info["methods_ranked"]
            }
            for feat, info in sorted_features
        ]

    def select_features(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        task_type: str = "classification",
        method: str = "tree",
        k: int = 10
    ) -> Dict[str, Any]:
        """
        Select top K important features.

        Args:
            X: Features DataFrame
            y: Target variable
            task_type: "classification" or "regression"
            method: Selection method ("tree", "rfe", "mutual_info")
            k: Number of features to select

        Returns:
            Dictionary with selected features and scores
        """
        feature_names = X.columns.tolist()
        k = min(k, len(feature_names))

        # Encode categorical columns
        X_encoded = X.copy()
        categorical_cols = X.select_dtypes(include=["object", "category"]).columns
        for col in categorical_cols:
            le = LabelEncoder()
            X_encoded[col] = le.fit_transform(X_encoded[col].astype(str))

        # Fill NaN values
        numerical_cols = X_encoded.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            if X_encoded[col].isnull().any():
                X_encoded[col] = X_encoded[col].fillna(X_encoded[col].median())

        if method == "tree":
            if task_type == "classification":
                model = RandomForestClassifier(n_estimators=100, random_state=42)
            else:
                model = RandomForestRegressor(n_estimators=100, random_state=42)

            selector = SelectFromModel(model, threshold="median")
            selector.fit(X_encoded, y)
            selected_mask = selector.get_support()

        elif method == "mutual_info":
            if task_type == "classification":
                selector = SelectKBest(mutual_info_classif, k=k)
            else:
                selector = SelectKBest(mutual_info_regression, k=k)

            selector.fit(X_encoded, y)
            selected_mask = selector.get_support()

        elif method == "rfe":
            if task_type == "classification":
                model = RandomForestClassifier(n_estimators=50, random_state=42)
            else:
                model = RandomForestRegressor(n_estimators=50, random_state=42)

            selector = RFE(model, n_features_to_select=k)
            selector.fit(X_encoded, y)
            selected_mask = selector.support_

            selector = RFE(model, n_features_to_select=k)
            selector.fit(X, y)
            selected_mask = selector.support_

        else:
            raise ValueError(f"Unknown method: {method}")

        selected_features = [f for f, s in zip(feature_names, selected_mask) if s]

        # Get scores if available
        scores = {}
        if hasattr(selector, "scores_"):
            scores = dict(zip(feature_names, selector.scores_))
        elif hasattr(selector, "estimator_"):
            if hasattr(selector.estimator_, "feature_importances_"):
                scores = dict(zip(feature_names, selector.estimator_.feature_importances_))

        return {
            "selected_features": selected_features,
            "n_selected": len(selected_features),
            "scores": scores,
            "method": method,
            "all_features": feature_names
        }

    def perform_pca(
        self,
        X: pd.DataFrame,
        n_components: Optional[int] = None,
        scale: bool = True
    ) -> Dict[str, Any]:
        """
        Perform PCA dimensionality reduction.

        Args:
            X: Features DataFrame
            n_components: Number of components (None for all)
            scale: Whether to scale features first

        Returns:
            PCA results with explained variance
        """
        # Encode categorical columns
        X_encoded = X.copy()
        categorical_cols = X.select_dtypes(include=["object", "category"]).columns
        for col in categorical_cols:
            le = LabelEncoder()
            X_encoded[col] = le.fit_transform(X_encoded[col].astype(str))

        # Fill NaN values
        numerical_cols = X_encoded.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            if X_encoded[col].isnull().any():
                X_encoded[col] = X_encoded[col].fillna(X_encoded[col].median())

        if scale:
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X_encoded)
        else:
            X_scaled = X_encoded.values

        n_components = min(n_components or X_encoded.shape[1], X_encoded.shape[1], X_encoded.shape[0])

        pca = PCA(n_components=n_components)
        X_pca = pca.fit_transform(X_scaled)

        explained_variance = pca.explained_variance_ratio_
        cumulative_variance = np.cumsum(explained_variance)

        # Find number of components for 95% variance
        n_components_95 = np.argmax(cumulative_variance >= 0.95) + 1

        return {
            "components": X_pca.tolist(),
            "explained_variance_ratio": explained_variance.tolist(),
            "cumulative_variance_ratio": cumulative_variance.tolist(),
            "n_components": n_components,
            "n_components_for_95_variance": n_components_95,
            "component_loadings": pd.DataFrame(
                pca.components_.T,
                index=X.columns,
                columns=[f"PC{i+1}" for i in range(n_components)]
            ).to_dict(),
            "singular_values": pca.singular_values_.tolist()
        }

    def generate_pca_chart(
        self,
        pca_results: Dict[str, Any],
        y: Optional[pd.Series] = None
    ) -> Dict[str, str]:
        """
        Generate PCA visualization charts.

        Args:
            pca_results: PCA results from perform_pca
            y: Optional target variable for coloring

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}

        components = np.array(pca_results["components"])
        explained_variance = pca_results["explained_variance_ratio"]

        # Scatter plot of first two components
        pc1 = components[:, 0]
        pc2 = components[:, 1]

        if y is not None:
            hue = y.values
        else:
            hue = None

        file_path, base64_str = self.chart_gen.create_pca_scatter(
            pc1=pc1,
            pc2=pc2,
            explained_variance=explained_variance,
            hue=hue,
            title="PCA: First Two Principal Components"
        )
        charts["pca_scatter"] = {"path": file_path, "base64": base64_str}
        self.charts_generated.append(file_path)

        # Explained variance bar chart
        n_show = min(10, len(explained_variance))
        variance_data = {
            f"PC{i+1}": explained_variance[i]
            for i in range(n_show)
        }

        file_path, base64_str = self.chart_gen.create_bar_chart(
            data=variance_data,
            title="Explained Variance by Component",
            xlabel="Principal Component",
            ylabel="Variance Ratio"
        )
        charts["pca_variance"] = {"path": file_path, "base64": base64_str}
        self.charts_generated.append(file_path)

        # Cumulative variance line chart
        cumulative = pca_results["cumulative_variance_ratio"]
        x = np.arange(1, len(cumulative) + 1)

        file_path, base64_str = self.chart_gen.create_line_chart(
            x=x,
            y=cumulative,
            title="Cumulative Explained Variance",
            xlabel="Number of Components",
            ylabel="Cumulative Variance Ratio",
            label="Cumulative"
        )
        charts["pca_cumulative"] = {"path": file_path, "base64": base64_str}
        self.charts_generated.append(file_path)

        return charts

    def suggest_new_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Suggest new feature engineering opportunities.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with feature engineering suggestions
        """
        suggestions = {
            "date_based": [],
            "interaction": [],
            "categorical_encoding": [],
            "aggregation": [],
            "text_based": []
        }

        for col in df.columns:
            col_lower = col.lower()

            # Date-based features
            if "date" in col_lower or "time" in col_lower or df[col].dtype == "datetime64":
                suggestions["date_based"].append({
                    "column": col,
                    "suggestions": ["year", "month", "day", "day_of_week", "quarter", "is_weekend"]
                })

            # Numerical interaction features
            if df[col].dtype in [np.number]:
                suggestions["interaction"].append({
                    "column": col,
                    "suggestions": ["log_transform", "sqrt_transform", "square", "reciprocal"]
                })

            # Categorical encoding
            if df[col].dtype in ["object", "category"]:
                unique_count = df[col].nunique()
                if unique_count <= 10:
                    suggestions["categorical_encoding"].append({
                        "column": col,
                        "unique_values": unique_count,
                        "suggestion": "One-hot encoding recommended"
                    })
                else:
                    suggestions["categorical_encoding"].append({
                        "column": col,
                        "unique_values": unique_count,
                        "suggestion": "Consider target encoding or frequency encoding"
                    })

            # Text-based features
            if df[col].dtype == "object":
                avg_length = df[col].astype(str).str.len().mean()
                suggestions["text_based"].append({
                    "column": col,
                    "avg_length": round(avg_length, 2),
                    "suggestions": ["character_count", "word_count", "contains_special"]
                })

        # Cross-column suggestions
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numerical_cols) >= 2:
            suggestions["aggregation"].append({
                "description": "Cross-column features",
                "suggestions": [
                    f"ratio_{numerical_cols[0]}_{numerical_cols[1]}",
                    f"sum_{numerical_cols[0]}_{numerical_cols[1]}",
                    f"difference_{numerical_cols[0]}_{numerical_cols[1]}"
                ]
            })

        return suggestions

    def create_polynomial_features(
        self,
        X: pd.DataFrame,
        degree: int = 2,
        interaction_only: bool = False
    ) -> pd.DataFrame:
        """
        Create polynomial and interaction features.

        Args:
            X: Features DataFrame
            degree: Polynomial degree
            interaction_only: Only interaction features (no powers)

        Returns:
            DataFrame with new features
        """
        poly = PolynomialFeatures(
            degree=degree,
            interaction_only=interaction_only,
            include_bias=False
        )

        X_poly = poly.fit_transform(X)

        feature_names = poly.get_feature_names_out(X.columns)
        return pd.DataFrame(X_poly, columns=feature_names, index=X.index)

    def transform_features(
        self,
        X: pd.DataFrame,
        method: str = "standard"
    ) -> Tuple[pd.DataFrame, Any]:
        """
        Apply feature transformations.

        Args:
            X: Features DataFrame
            method: Transformation method ("standard", "minmax", "robust")

        Returns:
            Tuple of (transformed DataFrame, scaler object)
        """
        # Encode categorical columns
        X_encoded = X.copy()
        categorical_cols = X.select_dtypes(include=["object", "category"]).columns
        for col in categorical_cols:
            le = LabelEncoder()
            X_encoded[col] = le.fit_transform(X_encoded[col].astype(str))

        # Fill NaN values
        numerical_cols = X_encoded.select_dtypes(include=[np.number]).columns
        for col in numerical_cols:
            if X_encoded[col].isnull().any():
                X_encoded[col] = X_encoded[col].fillna(X_encoded[col].median())

        if method == "standard":
            scaler = StandardScaler()
        elif method == "minmax":
            scaler = MinMaxScaler()
        elif method == "robust":
            scaler = RobustScaler()
        else:
            raise ValueError(f"Unknown method: {method}")

        X_transformed = pd.DataFrame(
            scaler.fit_transform(X_encoded),
            columns=X.columns,
            index=X.index
        )

        return X_transformed, scaler

    def get_feature_statistics(self, X: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate comprehensive feature statistics.

        Args:
            X: Features DataFrame

        Returns:
            Dictionary with feature statistics
        """
        stats = {}

        numerical_cols = X.select_dtypes(include=[np.number]).columns

        for col in numerical_cols:
            data = X[col].dropna()
            stats[col] = {
                "mean": float(data.mean()),
                "std": float(data.std()),
                "min": float(data.min()),
                "max": float(data.max()),
                "skewness": float(data.skew()),
                "kurtosis": float(data.kurtosis()),
                "unique_count": int(data.nunique()),
                "zero_count": int((data == 0).sum()),
                "negative_count": int((data < 0).sum())
            }

        return stats

    def run_full_feature_analysis(
        self,
        df: pd.DataFrame,
        target_column: str
    ) -> Dict[str, Any]:
        """
        Run complete feature engineering analysis.

        Args:
            df: Input DataFrame
            target_column: Target column name

        Returns:
            Complete feature engineering analysis results
        """
        self.charts_generated = []
        timestamp = datetime.now().isoformat()

        # Prepare data
        X = df.drop(columns=[target_column])
        y = df[target_column]

        # Determine task type
        if y.dtype == "object" or y.dtype.name == "category":
            task_type = "classification"
            le = LabelEncoder()
            y_encoded = pd.Series(le.fit_transform(y))
        else:
            task_type = "regression"
            y_encoded = y

        # Calculate importance
        importance_results = self.calculate_feature_importance(X, y_encoded, task_type)

        # Select features
        selection_results = self.select_features(X, y_encoded, task_type, k=min(10, X.shape[1]))

        # PCA analysis
        X_scaled, scaler = self.transform_features(X, "standard")
        pca_results = self.perform_pca(X_scaled, n_components=min(10, X.shape[1]))

        # Generate PCA charts
        pca_charts = self.generate_pca_chart(pca_results, y)

        # Feature suggestions
        suggestions = self.suggest_new_features(df)

        # Feature statistics
        stats = self.get_feature_statistics(X)

        return {
            "metadata": {
                "target_column": target_column,
                "task_type": task_type,
                "generated_at": timestamp
            },
            "feature_importance": {
                method: scores
                for method, scores in importance_results.items()
                if method != "combined_ranking"
            },
            "combined_ranking": importance_results["combined_ranking"],
            "feature_selection": selection_results,
            "pca_analysis": {
                "explained_variance_ratio": pca_results["explained_variance_ratio"],
                "cumulative_variance_ratio": pca_results["cumulative_variance_ratio"],
                "n_components_for_95_variance": pca_results["n_components_for_95_variance"],
                "component_loadings": pca_results["component_loadings"]
            },
            "pca_charts": pca_charts,
            "feature_suggestions": suggestions,
            "feature_statistics": stats,
            "summary": {
                "n_features_original": X.shape[1],
                "n_features_selected": selection_results["n_selected"],
                "total_charts_generated": len(self.charts_generated),
                "chart_paths": self.charts_generated
            }
        }


def run_full_feature_analysis(df: pd.DataFrame, target_column: str) -> Dict[str, Any]:
    """
    Convenience function to run complete feature engineering analysis.

    Args:
        df: Input DataFrame
        target_column: Target column name

    Returns:
        Complete feature engineering analysis results
    """
    fe_tools = FeatureEngineeringTools()
    return fe_tools.run_full_feature_analysis(df, target_column)


# Import LabelEncoder for the function
from sklearn.preprocessing import LabelEncoder
