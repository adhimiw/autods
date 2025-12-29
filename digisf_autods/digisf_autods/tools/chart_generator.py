"""
Chart Generation Utilities for DIGISF-AutoDS.

This module provides centralized chart generation with:
- Multiple output formats (PNG, Base64)
- Consistent styling
- Automatic saving and retrieval
"""

import os
import base64
import io
import logging
from typing import Optional, Tuple
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.figure import Figure

logger = logging.getLogger(__name__)


# Configure matplotlib for non-interactive use
plt.switch_backend("Agg")

# Set consistent style
sns.set_theme(style="whitegrid", palette="husl")
plt.rcParams.update({
    "figure.figsize": (10, 6),
    "font.size": 12,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "axes.unicode_minus": False
})


class ChartGenerator:
    """
    Centralized chart generation utility.

    Handles chart creation, saving, and Base64 encoding for
    seamless integration with the agent system.
    """

    def __init__(self, output_dir: str = "./data/output/charts"):
        """
        Initialize the chart generator.

        Args:
            output_dir: Directory to save chart images
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.chart_counter = 0

        logger.info(f"ChartGenerator initialized with output dir: {self.output_dir}")

    def _generate_filename(self, chart_type: str) -> str:
        """Generate a unique filename for a chart."""
        self.chart_counter += 1
        return f"{chart_type}_{self.chart_counter:04d}.png"

    def _create_figure(self, figsize: Tuple[int, int] = (10, 6)) -> Figure:
        """Create a new figure with consistent styling."""
        fig, ax = plt.subplots(figsize=figsize)
        return fig, ax

    def save_chart(
        self,
        fig: Figure,
        chart_type: str,
        filename: Optional[str] = None
    ) -> Tuple[str, str]:
        """
        Save a chart and return path and Base64 encoding.

        Args:
            fig: Matplotlib figure
            chart_type: Type of chart (for filename)
            filename: Custom filename (optional)

        Returns:
            Tuple of (file_path, base64_string)
        """
        if filename is None:
            filename = self._generate_filename(chart_type)

        file_path = self.output_dir / filename

        # Save the figure
        fig.savefig(file_path, format="png", facecolor="white", edgecolor="none")
        plt.close(fig)

        # Encode to Base64
        with open(file_path, "rb") as f:
            image_data = f.read()
            base64_str = base64.b64encode(image_data).decode("utf-8")

        logger.info(f"Saved chart: {file_path}")
        return str(file_path), f"data:image/png;base64,{base64_str}"

    def create_empty_chart(self, message: str) -> Tuple[str, str]:
        """Create an empty chart with a message."""
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.text(0.5, 0.5, message, ha="center", va="center", fontsize=14)
        ax.axis("off")

        return self.save_chart(fig, "empty")

    def create_bar_chart(
        self,
        data: dict,
        title: str,
        xlabel: str = "",
        ylabel: str = "",
        rotation: int = 45
    ) -> Tuple[str, str]:
        """Create a bar chart."""
        fig, ax = plt.subplots(figsize=(10, 6))

        labels = list(data.keys())
        values = list(data.values())

        bars = ax.bar(labels, values, color=sns.color_palette("husl", len(labels)))
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=rotation)

        # Add value labels on bars
        for bar, value in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                   f"{value:.3f}", ha="center", va="bottom", fontsize=10)

        return self.save_chart(fig, "bar")

    def create_heatmap(
        self,
        data: np.ndarray,
        title: str,
        xticklabels: Optional[list] = None,
        yticklabels: Optional[list] = None,
        cmap: str = "coolwarm",
        figsize: Tuple[int, int] = (12, 10)
    ) -> Tuple[str, str]:
        """Create a heatmap."""
        fig, ax = plt.subplots(figsize=figsize)

        sns.heatmap(
            data,
            annot=True,
            fmt=".2f",
            cmap=cmap,
            xticklabels=xticklabels,
            yticklabels=yticklabels,
            ax=ax,
            square=True,
            linewidths=0.5
        )
        ax.set_title(title)

        return self.save_chart(fig, "heatmap")

    def create_histogram(
        self,
        data: np.ndarray,
        title: str,
        xlabel: str = "",
        bins: int = 30,
        kde: bool = True
    ) -> Tuple[str, str]:
        """Create a histogram with optional KDE."""
        fig, ax = plt.subplots(figsize=(10, 6))

        sns.histplot(data, bins=bins, kde=kde, ax=ax, color="steelblue")
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Frequency")

        return self.save_chart(fig, "histogram")

    def create_boxplot(
        self,
        data: dict,
        title: str,
        ylabel: str = ""
    ) -> Tuple[str, str]:
        """Create a box plot."""
        fig, ax = plt.subplots(figsize=(10, 6))

        labels = list(data.keys())
        values = [np.array(v) for v in data.values()]

        bp = ax.boxplot(values, labels=labels, patch_artist=True)

        # Color the boxes
        colors = sns.color_palette("husl", len(labels))
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.7)

        ax.set_title(title)
        ax.set_ylabel(ylabel)
        ax.tick_params(axis="x", rotation=45)

        return self.save_chart(fig, "boxplot")

    def create_scatter_plot(
        self,
        x: np.ndarray,
        y: np.ndarray,
        title: str,
        xlabel: str = "",
        ylabel: str = "",
        hue: Optional[np.ndarray] = None,
        figsize: Tuple[int, int] = (10, 6)
    ) -> Tuple[str, str]:
        """Create a scatter plot."""
        fig, ax = plt.subplots(figsize=figsize)

        if hue is not None:
            scatter = ax.scatter(x, y, c=hue, cmap="viridis", alpha=0.7, s=50)
            plt.colorbar(scatter, ax=ax, label="Category")
        else:
            ax.scatter(x, y, alpha=0.7, s=50, c="steelblue")

        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)

        return self.save_chart(fig, "scatter")

    def create_line_chart(
        self,
        x: np.ndarray,
        y: np.ndarray,
        title: str,
        xlabel: str = "",
        ylabel: str = "",
        label: str = ""
    ) -> Tuple[str, str]:
        """Create a line chart."""
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.plot(x, y, marker="o", linewidth=2, label=label, color="steelblue")
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)

        if label:
            ax.legend()

        return self.save_chart(fig, "line")

    def create_pie_chart(
        self,
        data: dict,
        title: str,
        figsize: Tuple[int, int] = (10, 8)
    ) -> Tuple[str, str]:
        """Create a pie chart."""
        fig, ax = plt.subplots(figsize=figsize)

        labels = list(data.keys())
        values = list(data.values())
        colors = sns.color_palette("husl", len(values))

        wedges, texts, autotexts = ax.pie(
            values,
            labels=labels,
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            explode=[0.02] * len(values)
        )

        ax.set_title(title)

        return self.save_chart(fig, "pie")

    def create_multi_chart(
        self,
        charts: list,
        title: str,
        n_cols: int = 2,
        figsize: Tuple[int, int] = (15, 10)
    ) -> Tuple[str, str]:
        """Create a figure with multiple subplots."""
        n_charts = len(charts)
        n_rows = (n_charts + n_cols - 1) // n_cols

        fig, axes = plt.subplots(n_rows, n_cols, figsize=figsize)
        fig.suptitle(title)

        axes_flat = axes.flatten() if n_rows > 1 else [axes] if n_cols == 1 else axes.tolist()

        for idx, (ax, chart_func) in enumerate(zip(axes_flat, charts)):
            chart_func(ax)

        # Hide empty subplots
        for idx in range(n_charts, len(axes_flat)):
            axes_flat[idx].axis("off")

        return self.save_chart(fig, "multi")

    def create_model_comparison_chart(
        self,
        model_names: list,
        metrics: dict,
        title: str = "Model Comparison"
    ) -> Tuple[str, str]:
        """Create a model comparison bar chart."""
        fig, ax = plt.subplots(figsize=(12, 7))

        x = np.arange(len(model_names))
        width = 0.25
        multiplier = 0

        colors = sns.color_palette("husl", len(metrics))

        for idx, (metric_name, values) in enumerate(metrics.items()):
            offset = width * multiplier
            bars = ax.bar(x + offset, values, width, label=metric_name, color=colors[idx])
            multiplier += 1

        ax.set_ylabel("Score")
        ax.set_title(title)
        ax.set_xticks(x + width)
        ax.set_xticklabels(model_names)
        ax.legend(loc="upper left", ncols=len(metrics))
        ax.set_ylim(0, 1.1)

        return self.save_chart(fig, "model_comparison")

    def create_roc_curve(
        self,
        fpr_dict: dict,
        tpr_dict: dict,
        auc_dict: dict,
        title: str = "ROC Curves"
    ) -> Tuple[str, str]:
        """Create ROC curve comparison chart."""
        fig, ax = plt.subplots(figsize=(10, 8))

        colors = sns.color_palette("husl", len(fpr_dict))

        for idx, (model_name, fpr) in enumerate(fpr_dict.items()):
            tpr = tpr_dict[model_name]
            auc = auc_dict[model_name]
            ax.plot(fpr, tpr, color=colors[idx], linewidth=2,
                   label=f"{model_name} (AUC = {auc:.3f})")

        ax.plot([0, 1], [0, 1], "k--", linewidth=1, label="Random Classifier")
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel("False Positive Rate")
        ax.set_ylabel("True Positive Rate")
        ax.set_title(title)
        ax.legend(loc="lower right")
        ax.grid(True, alpha=0.3)

        return self.save_chart(fig, "roc_curves")

    def create_confusion_matrix_chart(
        self,
        cm: np.ndarray,
        labels: list,
        title: str = "Confusion Matrix"
    ) -> Tuple[str, str]:
        """Create confusion matrix heatmap."""
        fig, ax = plt.subplots(figsize=(8, 6))

        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
            xticklabels=labels,
            yticklabels=labels,
            ax=ax
        )
        ax.set_title(title)
        ax.set_ylabel("True Label")
        ax.set_xlabel("Predicted Label")

        return self.save_chart(fig, "confusion_matrix")

    def create_feature_importance_chart(
        self,
        feature_names: list,
        importance_scores: list,
        title: str = "Feature Importance",
        n_top: int = 20
    ) -> Tuple[str, str]:
        """Create horizontal bar chart for feature importance."""
        # Sort and limit to top N
        sorted_pairs = sorted(zip(feature_names, importance_scores),
                            key=lambda x: x[1], reverse=True)[:n_top]
        features, scores = zip(*sorted_pairs) if sorted_pairs else ([], [])

        fig, ax = plt.subplots(figsize=(10, 8))

        y_pos = np.arange(len(features))
        colors = sns.color_palette("viridis", len(features))

        ax.barh(y_pos, scores, align="center", color=colors)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(features)
        ax.invert_yaxis()
        ax.set_xlabel("Importance Score")
        ax.set_title(title)

        # Add value labels
        for i, (score, feature) in enumerate(zip(scores, features)):
            ax.text(score + 0.01, i, f"{score:.4f}", va="center", fontsize=9)

        return self.save_chart(fig, "feature_importance")

    def create_pca_scatter(
        self,
        pc1: np.ndarray,
        pc2: np.ndarray,
        explained_variance: list,
        hue: Optional[np.ndarray] = None,
        labels: Optional[list] = None,
        title: str = "PCA Visualization"
    ) -> Tuple[str, str]:
        """Create PCA scatter plot."""
        fig, ax = plt.subplots(figsize=(10, 8))

        if hue is not None:
            scatter = ax.scatter(pc1, pc2, c=hue, cmap="viridis", alpha=0.7, s=50)
            plt.colorbar(scatter, ax=ax, label="Category")
        else:
            ax.scatter(pc1, pc2, alpha=0.7, s=50, c="steelblue")

        ax.set_xlabel(f"PC1 ({explained_variance[0]:.1%} variance)")
        ax.set_ylabel(f"PC2 ({explained_variance[1]:.1%} variance)")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

        return self.save_chart(fig, "pca_scatter")

    def create_correlation_network(
        self,
        corr_matrix: np.ndarray,
        threshold: float = 0.5,
        title: str = "Correlation Network"
    ) -> Tuple[str, str]:
        """Create a simplified correlation network visualization."""
        fig, ax = plt.subplots(figsize=(12, 10))

        # Create mask for upper triangle
        mask = np.triu(np.ones_like(corr_matrix, dtype=bool))

        sns.heatmap(
            corr_matrix,
            mask=mask,
            annot=True,
            fmt=".2f",
            cmap="coolwarm",
            center=0,
            ax=ax,
            square=True,
            linewidths=0.5
        )
        ax.set_title(title)

        return self.save_chart(fig, "correlation_network")


# Global chart generator instance
_default_chart_generator: Optional[ChartGenerator] = None


def get_chart_generator(output_dir: str = "./data/output/charts") -> ChartGenerator:
    """Get or create the global chart generator instance."""
    global _default_chart_generator
    if _default_chart_generator is None:
        _default_chart_generator = ChartGenerator(output_dir)
    return _default_chart_generator
