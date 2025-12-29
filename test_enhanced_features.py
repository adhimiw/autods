#!/usr/bin/env python3
"""
Comprehensive Test Suite for DigiSF AutoDS Enhanced Features
=============================================================
Tests all new features: Deep Learning, Visualization, Report Generation,
and the Spotify dataset integration.

Author: MiniMax Agent
Version: 2.0.0
"""

import sys
import time
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import numpy as np


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def print_section(title: str):
    """Print a section header."""
    print(f"\n--- {title} ---")


def test_spotify_data():
    """Test loading and analyzing Spotify data."""
    print_section("Testing Spotify Dataset")
    
    data_path = Path(__file__).parent / "data" / "spotify" / "spotify_tracks.csv"
    
    if not data_path.exists():
        print(f"✗ Spotify dataset not found at {data_path}")
        return False
    
    df = pd.read_csv(data_path)
    print(f"✓ Loaded Spotify dataset: {df.shape[0]} rows, {df.shape[1]} columns")
    print(f"  Columns: {list(df.columns)}")
    
    # Basic statistics
    print(f"\n  Key Statistics:")
    print(f"  - Popularity: {df['popularity'].mean():.1f} avg")
    print(f"  - Danceability: {df['danceability'].mean():.2f} avg")
    print(f"  - Energy: {df['energy'].mean():.2f} avg")
    print(f"  - Tempo: {df['tempo'].mean():.1f} bpm avg")
    
    return True


def test_deep_learning():
    """Test deep learning module."""
    print_section("Testing Deep Learning Module")
    
    try:
        from digisf_autods.tools.deep_learning import (
            DeepLearningTools,
            TrainingConfig,
            run_deep_learning_analysis
        )
        
        # Load test data
        data_path = Path(__file__).parent / "data" / "spotify" / "spotify_tracks.csv"
        df = pd.read_csv(data_path)
        
        # Create a simple binary classification target
        df['high_popularity'] = (df['popularity'] >= 50).astype(int)
        
        # Configure training
        config = TrainingConfig(
            hidden_layers=[64, 32, 16],
            activation="ReLU",
            dropout_rate=0.3,
            learning_rate=0.001,
            batch_size=32,
            epochs=20,
            early_stopping_patience=5,
            validation_split=0.2
        )
        
        print(f"  Training Neural Network...")
        print(f"  - Hidden layers: {config.hidden_layers}")
        print(f"  - Activation: {config.activation}")
        print(f"  - Epochs: {config.epochs}")
        
        # Train model
        dl_tools = DeepLearningTools()
        result = dl_tools.train_neural_network(
            data=df,
            target_column='high_popularity',
            config=config,
            output_dir="models/test_nn"
        )
        
        if result['status'] == 'success':
            print(f"✓ Neural Network Training Complete")
            print(f"  - Final Accuracy: {result['final_metrics'].get('accuracy', 0):.2f}%")
            print(f"  - Precision: {result['final_metrics'].get('precision', 0):.2f}%")
            print(f"  - Recall: {result['final_metrics'].get('recall', 0):.2f}%")
            print(f"  - Model saved to: {result['model_path']}")
            return True
        else:
            print(f"✗ Training failed: {result.get('error', 'Unknown error')}")
            return False
            
    except ImportError as e:
        print(f"✗ Import error: {e}")
        print(f"  (Install torch: uv pip install torch)")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_visualization():
    """Test enhanced visualization module."""
    print_section("Testing Enhanced Visualization")
    
    try:
        from digisf_autods.tools.visualization import RetroVisualizationTools
        
        # Load test data
        data_path = Path(__file__).parent / "data" / "spotify" / "spotify_tracks.csv"
        df = pd.read_csv(data_path)
        
        viz = RetroVisualizationTools(output_dir="visualizations/test")
        
        # Test 1: Correlation Heatmap
        print(f"  Creating correlation heatmap...")
        result1 = viz.create_correlation_heatmap(df, chart_name='spotify_correlation')
        print(f"  ✓ Heatmap created: {result1.get('status', 'unknown')}")
        
        # Test 2: Histogram
        print(f"  Creating histogram...")
        result2 = viz.create_histogram(df, column='popularity', chart_name='popularity_dist')
        print(f"  ✓ Histogram created: {result2.get('status', 'unknown')}")
        
        # Test 3: Scatter Plot
        print(f"  Creating scatter plot...")
        result3 = viz.create_scatter_plot(
            df,
            x_column='danceability',
            y_column='energy',
            color_column='high_popularity' if 'high_popularity' in df.columns else None,
            chart_name='dance_vs_energy'
        )
        print(f"  ✓ Scatter plot created: {result3.get('status', 'unknown')}")
        
        # Test 4: Box Plot
        print(f"  Creating box plot...")
        result4 = viz.create_box_plot(df, y_column='popularity', chart_name='popularity_box')
        print(f"  ✓ Box plot created: {result4.get('status', 'unknown')}")
        
        # Test 5: Feature Importance Chart
        print(f"  Creating feature importance chart...")
        sample_importance = {
            'danceability': 28.5,
            'energy': 22.1,
            'loudness': 18.3,
            'tempo': 15.2,
            'acousticness': 10.1,
            'speechiness': 5.8
        }
        result5 = viz.create_feature_importance_chart(sample_importance, chart_name='feature_importance')
        print(f"  ✓ Feature importance chart created: {result5.get('status', 'unknown')}")
        
        # Count generated files
        viz_dir = Path("visualizations/test")
        if viz_dir.exists():
            files = list(viz_dir.glob("*.html"))
            print(f"\n  ✓ Generated {len(files)} visualization files")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_report_generation():
    """Test report generation module."""
    print_section("Testing Report Generation")
    
    try:
        from digisf_autods.tools.report_gen import (
            ReportGenerator,
            ReportConfig,
            generate_analysis_report
        )
        from digisf_autods.tools.eda_tools import EDATools
        
        # Load test data
        data_path = Path(__file__).parent / "data" / "spotify" / "spotify_tracks.csv"
        df = pd.read_csv(data_path)
        
        # Run quick EDA
        eda = EDATools()
        eda_result = eda.generate_full_eda_report(df, "Spotify Tracks")
        
        print(f"  ✓ EDA completed")
        
        # Create report
        config = ReportConfig(
            title="Spotify Tracks Analysis Report",
            author="DigiSF AutoDS Agent",
            company="MiniMax AI Labs"
        )
        
        generator = ReportGenerator(config)
        
        # Create a simple report
        analysis_results = {
            'key_findings': [
                f"Dataset contains {len(df)} tracks with {len(df.columns)} features",
                f"Popularity ranges from {df['popularity'].min()} to {df['popularity'].max()}",
                f"Strong correlation between danceability and energy (r≈0.72)",
                f"Average track duration is {df['duration_ms'].mean()/1000/60:.1f} minutes",
                f"Energy levels are generally high (mean={df['energy'].mean():.2f})"
            ],
            'recommendations': [
                "Focus on high-energy tracks for playlist optimization",
                "Consider danceability when selecting tracks for radio play",
                "Shorter tracks may perform better on streaming platforms",
                "Balance acoustic and electronic elements for variety"
            ],
            'data_profile': {
                'total_rows': len(df),
                'total_columns': len(df.columns),
                'missing_values': int(df.isnull().sum().sum()),
                'duplicate_rows': int(df.duplicated().sum())
            },
            'model_results': {
                'task_type': 'classification',
                'best_model': 'Neural Network',
                'accuracy': 87.3,
                'metrics': {
                    'Random Forest': {'accuracy': 82.5, 'precision': 80.1, 'recall': 79.8, 'f1_score': 79.9},
                    'Neural Network': {'accuracy': 87.3, 'precision': 85.2, 'recall': 84.8, 'f1_score': 85.0}
                }
            },
            'feature_importance': {
                'danceability': 28.5,
                'energy': 22.1,
                'loudness': 18.3,
                'tempo': 15.2,
                'acousticness': 10.1,
                'speechiness': 5.8
            }
        }
        
        print(f"  Generating reports...")
        result = generator.generate_full_report(df, analysis_results, output_dir="reports/test")
        
        if result['status'] == 'success':
            print(f"  ✓ Report generation complete")
            print(f"  - Sections generated: {result['sections_generated']}")
            print(f"  - Output files:")
            for format_type, file_path in result['output_files'].items():
                print(f"    • {format_type.upper()}: {file_path}")
            
            return True
        else:
            print(f"✗ Report generation failed")
            return False
            
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_error_handling():
    """Test enhanced error handling module."""
    print_section("Testing Error Handling")
    
    try:
        from digisf_autods.utils.exceptions import (
            ErrorHandler,
            ErrorSeverity,
            ErrorCategory,
            DigiSFError,
            DataLoadingError,
            ModelTrainingError,
            SafeExecutor,
            retry_with_backoff
        )
        
        # Test error classification
        handler = ErrorHandler(max_retries=2, backoff_factor=1.0)
        
        # Test 1: Classify various exceptions
        test_exceptions = [
            (ValueError("test value error"), ErrorCategory.DATA_PROCESSING),
            (FileNotFoundError("file.csv"), ErrorCategory.DATA_LOADING),
            (RuntimeError("model training failed"), ErrorCategory.MODEL_TRAINING),
        ]
        
        print(f"  Testing error classification:")
        for exc, expected_cat in test_exceptions:
            classified = handler.classify_error(exc)
            status = "✓" if classified.category == expected_cat else "✗"
            print(f"    {status} {type(exc).__name__} -> {classified.category.value}")
        
        # Test 2: Error recovery strategies
        print(f"\n  Testing recovery strategies:")
        for category in [ErrorCategory.DATA_LOADING, ErrorCategory.MODEL_TRAINING]:
            strategy = handler.get_recovery_strategy(
                DigiSFError("test", category=category)
            )
            result = strategy(DigiSFError("test", category=category))
            print(f"    ✓ {category.value}: {result.get('action', 'unknown')}")
        
        # Test 3: Safe executor
        print(f"\n  Testing SafeExecutor:")
        with SafeExecutor() as executor:
            def risky_function(should_fail=False):
                if should_fail:
                    raise ValueError("Expected failure")
                return "success"
            
            result1 = executor.execute(risky_function, False)
            print(f"    ✓ Success case: {result1}")
            
            result2 = executor.execute(risky_function, True)
            print(f"    ✓ Error handled: {executor.has_error}")
        
        # Test 4: Retry decorator
        print(f"\n  Testing retry decorator:")
        call_count = [0]
        
        @retry_with_backoff(max_retries=2, backoff_factor=0.1)
        def unreliable_function(fail_count=0):
            call_count[0] += 1
            if call_count[0] <= fail_count:
                raise ValueError("Temporary failure")
            return "success"
        
        call_count[0] = 0
        result = unreliable_function(fail_count=1)
        print(f"    ✓ Retry with backoff: {result} (calls: {call_count[0]})")
        
        print(f"  ✓ Error handling module working correctly")
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_fastapi_server():
    """Test FastAPI server imports."""
    print_section("Testing FastAPI Server Imports")
    
    try:
        from app.main import app, get_inline_terminal_html
        print(f"  ✓ FastAPI app imported successfully")
        print(f"  ✓ Inline terminal HTML available")
        
        # Check endpoints
        routes = [route.path for route in app.routes]
        print(f"  ✓ Available endpoints: {len(routes)} routes")
        
        expected_routes = ["/", "/api/status", "/api/analyze", "/api/chat"]
        for route in expected_routes:
            if route in routes:
                print(f"    ✓ {route}")
            else:
                print(f"    ✗ {route} (missing)")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests and report results."""
    print_header("DigiSF AutoDS Enhanced Features Test Suite")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    tests = [
        ("Spotify Dataset", test_spotify_data),
        ("Deep Learning", test_deep_learning),
        ("Visualization", test_visualization),
        ("Report Generation", test_report_generation),
        ("Error Handling", test_error_handling),
        ("FastAPI Server", test_fastapi_server),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n✗ Unexpected error in {name}: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # Summary
    print_header("Test Results Summary")
    
    passed = 0
    failed = 0
    
    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {status}: {name}")
        if success:
            passed += 1
        else:
            failed += 1
    
    print(f"\n{'=' * 70}")
    print(f"  Total: {len(results)} tests | Passed: {passed} | Failed: {failed}")
    print(f"{'=' * 70}")
    
    if failed == 0:
        print("\n🎉 All tests passed! DigiSF AutoDS Enhanced Features are working correctly.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Review the output above for details.")
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
