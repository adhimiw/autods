"""
Exploratory Data Analysis (EDA) Tools for DIGISF-AutoDS.

This module provides comprehensive EDA capabilities with visualizations
for data understanding and insight generation.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

from .chart_generator import ChartGenerator, get_chart_generator

logger = logging.getLogger(__name__)


class EDATools:
    """
    Comprehensive EDA Tools for Data Analysis.

    Provides functions for:
    - Data overview and summary statistics
    - Missing value analysis
    - Distribution analysis
    - Correlation analysis
    - Outlier detection
    - Categorical analysis
    - Full EDA report generation
    """

    def __init__(self, chart_generator: Optional[ChartGenerator] = None):
        """
        Initialize EDA tools.

        Args:
            chart_generator: ChartGenerator instance (uses global if not provided)
        """
        self.chart_gen = chart_generator or get_chart_generator()
        self.charts_generated = []

    def get_data_overview(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Get comprehensive data overview.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with data overview information
        """
        overview = {
            "shape": {
                "rows": df.shape[0],
                "columns": df.shape[1]
            },
            "columns": {
                col: {
                    "dtype": str(df[col].dtype),
                    "non_null": df[col].count(),
                    "null_count": df[col].isnull().sum(),
                    "null_percentage": round(df[col].isnull().sum() / len(df) * 100, 2),
                    "unique_count": df[col].nunique(),
                    "memory_usage_mb": round(df[col].memory_usage(deep=True) / 1024**2, 3)
                }
                for col in df.columns
            },
            "data_types": df.dtypes.astype(str).to_dict(),
            "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1024**2, 3),
            "duplicate_rows": df.duplicated().sum(),
            "sample_data": df.head(5).to_dict(orient="records")
        }

        return overview

    def generate_data_overview_chart(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Generate charts for data overview.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with chart file paths and Base64 data
        """
        charts = {}

        # Data types distribution
        dtype_counts = df.dtypes.astype(str).value_counts()
        file_path, base64_str = self.chart_gen.create_bar_chart(
            data=dtype_counts.to_dict(),
            title="Data Types Distribution",
            xlabel="Data Type",
            ylabel="Count"
        )
        charts["dtype_distribution"] = {"path": file_path, "base64": base64_str}
        self.charts_generated.append(file_path)

        # Missing values chart
        missing = df.isnull().sum()
        missing = missing[missing > 0]
        if len(missing) > 0:
            file_path, base64_str = self.chart_gen.create_bar_chart(
                data=missing.to_dict(),
                title="Missing Values by Column",
                xlabel="Column",
                ylabel="Missing Count",
                rotation=90
            )
            charts["missing_values"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        return charts

    def analyze_missing_values(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Comprehensive missing value analysis.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with missing value analysis
        """
        total_missing = df.isnull().sum().sum()
        total_cells = df.shape[0] * df.shape[1]
        overall_percentage = round(total_missing / total_cells * 100, 2)

        missing_by_column = df.isnull().sum()
        missing_by_column = missing_by_column[missing_by_column > 0]

        missing_by_row = df.isnull().sum(axis=1)
        rows_with_missing = (missing_by_row > 0).sum()
        rows_complete = len(df) - rows_with_missing

        analysis = {
            "total_missing_values": int(total_missing),
            "overall_percentage": overall_percentage,
            "columns_with_missing": len(missing_by_column),
            "rows_with_missing": int(rows_with_missing),
            "rows_complete": int(rows_complete),
            "column_details": {
                col: {
                    "count": int(missing),
                    "percentage": round(missing / len(df) * 100, 2)
                }
                for col, missing in missing_by_column.items()
            },
            "missing_pattern": "No missing values" if len(missing_by_column) == 0 else "Random"
        }

        return analysis

    def generate_missing_values_chart(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Generate visualizations for missing value analysis.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}

        # Missing values heatmap
        if df.isnull().sum().sum() > 0:
            # Create actual heatmap
            fig, ax = self.chart_gen._create_figure(figsize=(14, 8))
            # Convert boolean to int for visualization
            missing_mask = df.isnull().astype(int)
            sns.heatmap(missing_mask, cbar=True, yticklabels=False, ax=ax,
                       cmap="YlOrRd", annot=False)
            ax.set_title("Missing Values Heatmap (Red = Missing)")
            file_path, base64_str = self.chart_gen.save_chart(fig, "missing_heatmap")
            charts["missing_heatmap"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        # Missing values by column
        missing = df.isnull().sum()
        missing = missing[missing > 0]
        if len(missing) > 0:
            file_path, base64_str = self.chart_gen.create_bar_chart(
                data=missing.to_dict(),
                title="Missing Values by Column",
                xlabel="Column",
                ylabel="Count",
                rotation=45
            )
            charts["missing_by_column"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        return charts

    def analyze_distributions(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze distributions of numerical and categorical variables.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with distribution analysis
        """
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

        analysis = {
            "numerical_columns": {
                col: {
                    "mean": round(df[col].mean(), 4),
                    "std": round(df[col].std(), 4),
                    "min": round(df[col].min(), 4),
                    "max": round(df[col].max(), 4),
                    "median": round(df[col].median(), 4),
                    "skewness": round(df[col].skew(), 4),
                    "kurtosis": round(df[col].kurtosis(), 4),
                    "q1": round(df[col].quantile(0.25), 4),
                    "q3": round(df[col].quantile(0.75), 4),
                    "iqr": round(df[col].quantile(0.75) - df[col].quantile(0.25), 4)
                }
                for col in numerical_cols
            },
            "categorical_columns": {
                col: {
                    "unique_values": int(df[col].nunique()),
                    "top_values": df[col].value_counts().head(5).to_dict()
                }
                for col in categorical_cols
            }
        }

        return analysis

    def generate_distribution_charts(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Generate distribution visualization charts.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

        # Histograms for numerical columns
        for col in numerical_cols[:6]:  # Limit to 6 columns
            data = df[col].dropna()
            if len(data) > 0:
                file_path, base64_str = self.chart_gen.create_histogram(
                    data=data.values,
                    title=f"Distribution of {col}",
                    xlabel=col,
                    bins=30,
                    kde=True
                )
                charts[f"histogram_{col}"] = {"path": file_path, "base64": base64_str}
                self.charts_generated.append(file_path)

        # Box plots for numerical columns
        if len(numerical_cols) > 0:
            numerical_data = {col: df[col].dropna().values for col in numerical_cols[:8]}
            file_path, base64_str = self.chart_gen.create_boxplot(
                data=numerical_data,
                title="Numerical Features Distribution (Box Plot)",
                ylabel="Value"
            )
            charts["boxplot_numerical"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        # Count plots for categorical columns
        for col in categorical_cols[:4]:  # Limit to 4 columns
            value_counts = df[col].value_counts().head(10)
            if len(value_counts) > 0:
                file_path, base64_str = self.chart_gen.create_bar_chart(
                    data=value_counts.to_dict(),
                    title=f"Value Counts for {col}",
                    xlabel=col,
                    ylabel="Count",
                    rotation=45
                )
                charts[f"countplot_{col}"] = {"path": file_path, "base64": base64_str}
                self.charts_generated.append(file_path)

        return charts

    def analyze_correlations(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze correlations between numerical variables.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with correlation analysis
        """
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numerical_cols) < 2:
            return {"message": "Insufficient numerical columns for correlation analysis"}

        corr_matrix = df[numerical_cols].corr()

        # Find strong correlations
        strong_correlations = []
        for i in range(len(corr_matrix.columns)):
            for j in range(i + 1, len(corr_matrix.columns)):
                corr_value = corr_matrix.iloc[i, j]
                if abs(corr_value) >= 0.5:
                    strong_correlations.append({
                        "feature_1": corr_matrix.columns[i],
                        "feature_2": corr_matrix.columns[j],
                        "correlation": round(corr_value, 4),
                        "strength": "Strong" if abs(corr_value) >= 0.7 else "Moderate",
                        "direction": "Positive" if corr_value > 0 else "Negative"
                    })

        strong_correlations.sort(key=lambda x: abs(x["correlation"]), reverse=True)

        return {
            "correlation_matrix": corr_matrix.to_dict(),
            "strong_correlations": strong_correlations,
            "top_positive_correlations": [c for c in strong_correlations if c["direction"] == "Positive"][:5],
            "top_negative_correlations": [c for c in strong_correlations if c["direction"] == "Negative"][:5]
        }

    def generate_correlation_charts(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Generate correlation visualization charts.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numerical_cols) < 2:
            return charts

        corr_matrix = df[numerical_cols].corr()

        # Full correlation heatmap
        file_path, base64_str = self.chart_gen.create_heatmap(
            data=corr_matrix.values,
            title="Correlation Heatmap",
            xticklabels=numerical_cols,
            yticklabels=numerical_cols,
            figsize=(12, 10)
        )
        charts["correlation_heatmap"] = {"path": file_path, "base64": base64_str}
        self.charts_generated.append(file_path)

        # Clustered heatmap for better visualization
        if len(numerical_cols) > 3:
            try:
                file_path, base64_str = self.chart_gen.create_empty_chart(
                    "Clustered Correlation Heatmap"
                )
                fig, ax = self.chart_gen._create_figure(figsize=(12, 10))
                sns.clustermap(
                    corr_matrix,
                    annot=True,
                    fmt=".2f",
                    cmap="coolwarm",
                    center=0,
                    figsize=(12, 10)
                )
                plt.close()
                file_path, base64_str = self.chart_gen.save_chart(fig, "clustered_correlation")
                charts["clustered_correlation"] = {"path": file_path, "base64": base64_str}
                self.charts_generated.append(file_path)
            except Exception as e:
                logger.warning(f"Could not create clustered correlation: {e}")

        return charts

    def detect_outliers(self, df: pd.DataFrame, method: str = "iqr") -> Dict[str, Any]:
        """
        Detect outliers in numerical columns.

        Args:
            df: Input DataFrame
            method: Detection method ("iqr" or "zscore")

        Returns:
            Dictionary with outlier analysis
        """
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        outliers_info = {}

        for col in numerical_cols:
            data = df[col].dropna()
            if len(data) == 0:
                continue

            if method == "iqr":
                q1 = data.quantile(0.25)
                q3 = data.quantile(0.75)
                iqr = q3 - q1
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr
                outliers = data[(data < lower_bound) | (data > upper_bound)]
                method_name = "IQR (1.5 * IQR)"
            else:
                mean = data.mean()
                std = data.std()
                lower_bound = mean - 3 * std
                upper_bound = mean + 3 * std
                outliers = data[(data < lower_bound) | (data > upper_bound)]
                method_name = "Z-Score (3 std)"

            if len(outliers) > 0:
                outliers_info[col] = {
                    "outlier_count": int(len(outliers)),
                    "outlier_percentage": round(len(outliers) / len(data) * 100, 2),
                    "lower_bound": round(lower_bound, 4),
                    "upper_bound": round(upper_bound, 4),
                    "outlier_values": outliers.head(10).tolist()
                }

        return {
            "method": method_name,
            "columns_with_outliers": len(outliers_info),
            "outlier_details": outliers_info
        }

    def generate_outlier_charts(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Generate outlier visualization charts.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        # Box plots for outlier visualization
        if len(numerical_cols) > 0:
            numerical_data = {col: df[col].dropna().values for col in numerical_cols[:8]}
            file_path, base64_str = self.chart_gen.create_boxplot(
                data=numerical_data,
                title="Box Plots for Outlier Detection",
                ylabel="Value"
            )
            charts["outlier_boxplots"] = {"path": file_path, "base64": base64_str}
            self.charts_generated.append(file_path)

        return charts

    def analyze_categorical_variables(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze categorical variables in detail.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with categorical analysis
        """
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

        analysis = {
            "categorical_columns": len(categorical_cols),
            "details": {}
        }

        for col in categorical_cols:
            value_counts = df[col].value_counts()
            total_unique = df[col].nunique()

            # Calculate entropy
            probs = value_counts / len(df)
            entropy = -np.sum(probs * np.log2(probs + 1e-10))

            analysis["details"][col] = {
                "unique_values": int(total_unique),
                "value_counts": value_counts.to_dict(),
                "entropy": round(entropy, 4),
                "cardinality": "High" if total_unique > 10 else "Low",
                "mode": value_counts.index[0] if len(value_counts) > 0 else None,
                "mode_frequency": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0
            }

        return analysis

    def generate_categorical_charts(self, df: pd.DataFrame) -> Dict[str, str]:
        """
        Generate charts for categorical variable analysis.

        Args:
            df: Input DataFrame

        Returns:
            Dictionary with chart paths and Base64 data
        """
        charts = {}
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()

        for col in categorical_cols[:6]:
            value_counts = df[col].value_counts().head(10)
            if len(value_counts) > 0:
                file_path, base64_str = self.chart_gen.create_pie_chart(
                    data=value_counts.to_dict(),
                    title=f"Distribution of {col}"
                )
                charts[f"pie_{col}"] = {"path": file_path, "base64": base64_str}
                self.charts_generated.append(file_path)

        return charts

    def generate_full_eda_report(
        self,
        df: pd.DataFrame,
        dataset_name: str = "Dataset"
    ) -> Dict[str, Any]:
        """
        Generate a comprehensive EDA report with all analyses and charts.

        Args:
            df: Input DataFrame
            dataset_name: Name for the report

        Returns:
            Complete EDA report dictionary
        """
        self.charts_generated = []
        timestamp = datetime.now().isoformat()

        report = {
            "metadata": {
                "dataset_name": dataset_name,
                "generated_at": timestamp,
                "tool_version": "1.0.0"
            },
            "overview": self.get_data_overview(df),
            "missing_analysis": self.analyze_missing_values(df),
            "distribution_analysis": self.analyze_distributions(df),
            "correlation_analysis": self.analyze_correlations(df),
            "outlier_analysis": self.detect_outliers(df),
            "categorical_analysis": self.analyze_categorical_variables(df),
            "insights": [],
            "recommendations": []
        }

        # Generate all charts
        report["charts"] = {
            "overview_charts": self.generate_data_overview_chart(df),
            "missing_charts": self.generate_missing_values_chart(df),
            "distribution_charts": self.generate_distribution_charts(df),
            "correlation_charts": self.generate_correlation_charts(df),
            "outlier_charts": self.generate_outlier_charts(df),
            "categorical_charts": self.generate_categorical_charts(df)
        }

        # Generate automatic insights
        report["insights"] = self._generate_insights(df, report)
        report["recommendations"] = self._generate_recommendations(report)

        report["summary"] = {
            "total_charts_generated": len(self.charts_generated),
            "chart_paths": self.charts_generated
        }

        return report

    def _generate_insights(self, df: pd.DataFrame, report: Dict) -> List[str]:
        """Generate automatic data insights."""
        insights = []

        # Shape insights
        if df.shape[0] > 10000:
            insights.append(f"Large dataset with {df.shape[0]} rows and {df.shape[1]} columns")
        elif df.shape[0] < 100:
            insights.append(f"Small dataset with only {df.shape[0]} rows")

        # Missing value insights
        missing_cols = report["missing_analysis"]["columns_with_missing"]
        if missing_cols > 0:
            insights.append(f"Data quality concern: {missing_cols} columns have missing values")
            if report["missing_analysis"]["overall_percentage"] > 10:
                insights.append("High missing value rate may require imputation or removal")

        # Correlation insights
        strong_corrs = report["correlation_analysis"]["strong_correlations"]
        if len(strong_corrs) > 0:
            top_corr = strong_corrs[0]
            insights.append(f"Strong correlation between '{top_corr['feature_1']}' and '{top_corr['feature_2']}' ({top_corr['correlation']:.2f})")

        # Outlier insights
        outlier_cols = report["outlier_analysis"]["columns_with_outliers"]
        if outlier_cols > 0:
            insights.append(f"Outliers detected in {outlier_cols} numerical columns")

        # Categorical insights
        cat_cols = report["categorical_analysis"]["categorical_columns"]
        if cat_cols > 0:
            insights.append(f"Dataset contains {cat_cols} categorical columns for encoding")

        return insights

    def _generate_recommendations(self, report: Dict) -> List[str]:
        """Generate data processing recommendations."""
        recommendations = []

        # Missing value recommendations
        if report["missing_analysis"]["overall_percentage"] > 5:
            recommendations.append("Consider using mean/median imputation or forward-fill for missing values")

        # Outlier recommendations
        if report["outlier_analysis"]["columns_with_outliers"] > 0:
            recommendations.append("Consider outlier treatment (capping, transformation, or removal) for affected columns")

        # Feature engineering recommendations
        if report["categorical_analysis"]["categorical_columns"] > 0:
            recommendations.append("Apply one-hot encoding or label encoding for categorical variables")

        # Correlation recommendations
        strong_corrs = report["correlation_analysis"]["strong_correlations"]
        if len(strong_corrs) > 3:
            recommendations.append("Consider removing highly correlated features to reduce multicollinearity")

        return recommendations


def run_full_eda(df: pd.DataFrame, dataset_name: str = "Dataset") -> Dict[str, Any]:
    """
    Convenience function to run complete EDA analysis.

    Args:
        df: Input DataFrame
        dataset_name: Name for the report

    Returns:
        Complete EDA report
    """
    eda_tools = EDATools()
    return eda_tools.generate_full_eda_report(df, dataset_name)
