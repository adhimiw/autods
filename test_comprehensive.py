#!/usr/bin/env python3
"""
Comprehensive Test for DIGISF-AutoDS - EDA, ML, and Feature Engineering

This script tests all the new capabilities:
- EDA with visualizations
- ML model comparison with charts
- Feature engineering with PCA and importance analysis
"""

import os
import sys
import json
from pathlib import Path

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

from digisf_autods.agents import PlannerAgent
from digisf_autods.tools.eda_tools import EDATools
from digisf_autods.tools.ml_tools import MLTools
from digisf_autods.tools.feature_tools import FeatureEngineeringTools


def create_sample_dataset():
    """Create a sample dataset for testing."""
    import pandas as pd
    import numpy as np

    np.random.seed(42)
    n_samples = 500

    # Create features
    data = {
        "age": np.random.randint(18, 70, n_samples),
        "income": np.random.normal(50000, 15000, n_samples),
        "spending_score": np.random.randint(1, 100, n_samples),
        "hours_worked": np.random.randint(20, 60, n_samples),
        "experience_years": np.random.randint(0, 30, n_samples),
        "education_level": np.random.choice(["High School", "Bachelor", "Master", "PhD"], n_samples),
        "city_tier": np.random.choice(["Tier1", "Tier2", "Tier3"], n_samples),
    }

    df = pd.DataFrame(data)

    # Add some missing values
    df.loc[np.random.choice(n_samples, 20), "income"] = np.nan
    df.loc[np.random.choice(n_samples, 10), "hours_worked"] = np.nan

    # Create target variable (churn prediction)
    churn_prob = (
        0.3 * (df["age"] < 30).astype(int) +
        0.2 * (df["income"] < 40000).astype(int) +
        0.3 * (df["spending_score"] > 70).astype(int) -
        0.2 * (df["experience_years"] > 10).astype(int)
    )
    df["churn"] = (np.random.random(n_samples) < (0.3 + churn_prob * 0.3)).astype(int)

    return df


def test_eda_tools():
    """Test EDA tools with sample data."""
    print("\n" + "="*60)
    print("Testing EDA Tools")
    print("="*60)

    df = create_sample_dataset()

    eda_tools = EDATools()

    # Test data overview
    overview = eda_tools.get_data_overview(df)
    print(f"\n✅ Data Overview:")
    print(f"   Shape: {overview['shape']}")
    print(f"   Memory: {overview['memory_usage_mb']} MB")

    # Test missing value analysis
    missing = eda_tools.analyze_missing_values(df)
    print(f"\n✅ Missing Value Analysis:")
    print(f"   Total missing: {missing['total_missing_values']}")
    print(f"   Columns with missing: {missing['columns_with_missing']}")

    # Test distribution analysis
    distributions = eda_tools.analyze_distributions(df)
    print(f"\n✅ Distribution Analysis:")
    print(f"   Numerical columns: {len(distributions['numerical_columns'])}")
    print(f"   Categorical columns: {len(distributions['categorical_columns'])}")

    # Test correlation analysis
    correlations = eda_tools.analyze_correlations(df)
    print(f"\n✅ Correlation Analysis:")
    print(f"   Strong correlations: {len(correlations['strong_correlations'])}")

    # Test outlier detection
    outliers = eda_tools.detect_outliers(df)
    print(f"\n✅ Outlier Detection:")
    print(f"   Columns with outliers: {outliers['columns_with_outliers']}")

    # Test full EDA report
    print(f"\n📊 Generating full EDA report...")
    report = eda_tools.generate_full_eda_report(df, "Test Dataset")

    print(f"\n✅ Full EDA Report:")
    print(f"   Charts generated: {report['summary']['total_charts_generated']}")
    print(f"   Insights: {len(report['insights'])}")
    print(f"   Recommendations: {len(report['recommendations'])}")

    return report


def test_ml_tools():
    """Test ML tools with sample data."""
    print("\n" + "="*60)
    print("Testing ML Tools")
    print("="*60)

    df = create_sample_dataset()

    ml_tools = MLTools()

    # Test data preparation
    print(f"\n📦 Preparing data...")
    prepared = ml_tools.prepare_data(df, "churn")
    print(f"   Task type: {prepared['task_type']}")
    print(f"   Features: {prepared['n_features']}")
    print(f"   Train samples: {prepared['n_samples_train']}")
    print(f"   Test samples: {prepared['n_samples_test']}")

    # Test model training
    print(f"\n🤖 Training models...")
    training = ml_tools.train_models(
        prepared["X_train_scaled"],
        prepared["y_train"],
        prepared["task_type"]
    )
    print(f"   Models trained: {len(training['models'])}")

    # Test model evaluation
    print(f"\n📊 Evaluating models...")
    evaluation = ml_tools.evaluate_models(
        training["models"],
        prepared["X_test_scaled"],
        prepared["y_test"],
        prepared["task_type"]
    )

    print(f"\n   Model Performance:")
    for name, result in evaluation.items():
        if "error" not in result:
            print(f"   - {name}: Accuracy={result['metrics']['accuracy']:.4f}")

    # Test full ML pipeline
    print(f"\n🚀 Running full ML pipeline...")
    results = ml_tools.run_full_ml_pipeline(df, "churn", "Test Dataset")

    print(f"\n✅ ML Pipeline Results:")
    print(f"   Best model: {results['best_model']['name']}")
    print(f"   Best score: {results['best_model']['score']:.4f}")
    print(f"   Charts generated: {results['summary']['total_charts_generated']}")

    return results


def test_feature_tools():
    """Test feature engineering tools."""
    print("\n" + "="*60)
    print("Testing Feature Engineering Tools")
    print("="*60)

    df = create_sample_dataset()

    fe_tools = FeatureEngineeringTools()

    # Test feature importance
    print(f"\n📊 Calculating feature importance...")
    X = df.drop(columns=["churn"])
    y = df["churn"]

    importance = fe_tools.calculate_feature_importance(X, y, "classification")
    print(f"   Methods used: {len([k for k in importance.keys() if k not in ['combined_ranking']])}")
    print(f"   Top feature: {importance['combined_ranking'][0]['feature']}")

    # Test feature selection
    print(f"\n⚙️ Selecting features...")
    selection = fe_tools.select_features(X, y, "classification", k=5)
    print(f"   Selected features: {selection['n_selected']}")

    # Test PCA
    print(f"\n🔬 Performing PCA...")
    X_scaled, _ = fe_tools.transform_features(X, "standard")
    pca = fe_tools.perform_pca(X_scaled, n_components=5)
    print(f"   Components: {pca['n_components']}")
    print(f"   Variance for 95%: {pca['n_components_for_95_variance']} components")

    # Test feature suggestions
    print(f"\n💡 Feature suggestions:")
    suggestions = fe_tools.suggest_new_features(df)
    print(f"   Date-based: {len(suggestions['date_based'])}")
    print(f"   Interaction: {len(suggestions['interaction'])}")
    print(f"   Categorical: {len(suggestions['categorical_encoding'])}")

    # Test full feature analysis
    print(f"\n🚀 Running full feature analysis...")
    results = fe_tools.run_full_feature_analysis(df, "churn")

    print(f"\n✅ Feature Analysis Results:")
    print(f"   Original features: {results['summary']['n_features_original']}")
    print(f"   Selected features: {results['summary']['n_features_selected']}")
    print(f"   Charts generated: {results['summary']['total_charts_generated']}")

    return results


def test_planner_agent_integration():
    """Test PlannerAgent with new capabilities."""
    print("\n" + "="*60)
    print("Testing PlannerAgent Integration")
    print("="*60)

    # Initialize agent
    agent = PlannerAgent(
        model_id="Qwen/Qwen3-Coder-480B-A35B-Instruct",
        verbose=True
    )

    print(f"\n✅ Agent initialized")
    print(f"   Model: {agent.model_id}")

    # Test with sample data
    df = create_sample_dataset()

    # Test EDA
    print(f"\n🔍 Running EDA through agent...")
    eda_report = agent.run_eda(df, "Sample Dataset")
    print(f"   Charts: {eda_report['summary']['total_charts_generated']}")

    # Test ML Pipeline
    print(f"\n🤖 Running ML pipeline through agent...")
    ml_results = agent.run_ml_pipeline(df, "churn", "Sample Dataset")
    print(f"   Best model: {ml_results['best_model']['name']}")

    # Test Feature Analysis
    print(f"\n⚙️ Running feature analysis through agent...")
    feature_results = agent.run_feature_analysis(df, "churn")
    print(f"   Selected features: {feature_results['summary']['n_features_selected']}")

    # Test complete analysis
    print(f"\n🚀 Running complete analysis through agent...")
    full_results = agent.analyze_and_predict(df, "churn", "Full Analysis")

    print(f"\n✅ Complete Analysis:")
    print(f"   EDA insights: {len(full_results['eda_report']['insights'])}")
    print(f"   Best model: {full_results['ml_results']['best_model']['name']}")

    return full_results


def main():
    """Run all tests."""
    print("="*60)
    print("DIGISF-AutoDS Comprehensive Test Suite")
    print("="*60)

    try:
        # Run all tests
        eda_results = test_eda_tools()
        ml_results = test_ml_tools()
        feature_results = test_feature_tools()
        agent_results = test_planner_agent_integration()

        # Summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)

        total_charts = (
            eda_results['summary']['total_charts_generated'] +
            ml_results['summary']['total_charts_generated'] +
            feature_results['summary']['total_charts_generated']
        )

        print(f"\n✅ All tests passed!")
        print(f"📊 Total charts generated: {total_charts}")
        print(f"🏆 Best model: {ml_results['best_model']['name']} ({ml_results['best_model']['score']:.4f})")
        print(f"📁 Output directory: ./data/output/charts/")

        # List generated charts
        charts_dir = Path("./data/output/charts")
        if charts_dir.exists():
            charts = list(charts_dir.glob("*.png"))
            print(f"\n📋 Generated Charts ({len(charts)}):")
            for chart in sorted(charts)[:10]:
                print(f"   - {chart.name}")
            if len(charts) > 10:
                print(f"   ... and {len(charts) - 10} more")

        print("\n" + "="*60)
        print("All tests completed successfully! ✅")
        print("="*60)

        return 0

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
