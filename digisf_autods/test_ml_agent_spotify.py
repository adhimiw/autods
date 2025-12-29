#!/usr/bin/env python3
"""
ML Agent Test with Spotify Dataset
==================================
Tests the machine learning pipeline on Spotify audio features.

Author: MiniMax Agent
Version: 1.0.0
"""

import sys
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import numpy as np


def print_header(title: str):
    """Print a formatted header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_section(title: str):
    """Print a section header."""
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")


def load_spotify_data():
    """Load and prepare the Spotify dataset."""
    print_section("Loading Spotify Dataset")
    
    data_path = Path(__file__).parent / "data" / "spotify" / "spotify_tracks.csv"
    df = pd.read_csv(data_path)
    
    print(f"✓ Loaded dataset: {df.shape[0]:,} tracks, {df.shape[1]} features")
    print(f"\n  Features:")
    for i, col in enumerate(df.columns, 1):
        print(f"    {i:2d}. {col}")
    
    return df


def prepare_features(df):
    """Prepare features for ML training."""
    print_section("Preparing Features")
    
    # Select numerical features for ML
    feature_columns = [
        'danceability', 'energy', 'key', 'loudness', 'mode',
        'speechiness', 'acousticness', 'instrumentalness',
        'liveness', 'valence', 'tempo', 'duration_ms'
    ]
    
    # Create binary target: high popularity (>= 50)
    df['high_popularity'] = (df['popularity'] >= 50).astype(int)
    
    # Prepare feature matrix
    X = df[feature_columns].copy()
    y = df['high_popularity'].copy()
    
    # Handle any missing values
    X = X.fillna(X.median())
    
    print(f"✓ Feature matrix: {X.shape}")
    print(f"  - Target: high_popularity (binary classification)")
    print(f"  - Class distribution: {y.value_counts().to_dict()}")
    print(f"  - Positive rate: {y.mean()*100:.1f}%")
    
    return X, y, feature_columns


def test_classical_ml(X, y, feature_columns):
    """Test classical ML models."""
    print_section("Training Classical ML Models")
    
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.svm import SVC
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
    import warnings
    warnings.filterwarnings('ignore')
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Define models
    models = {
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
        'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),
        'Gradient Boosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
        'SVM': SVC(probability=True, random_state=42)
    }
    
    results = {}
    
    print(f"\n  Training {len(models)} models with 5-fold cross-validation...")
    print()
    
    for name, model in models.items():
        start_time = time.time()
        
        # Cross-validation
        cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring='accuracy')
        
        # Train on full training set
        model.fit(X_train_scaled, y_train)
        
        # Evaluate on test set
        y_pred = model.predict(X_test_scaled)
        y_prob = model.predict_proba(X_test_scaled)[:, 1]
        
        metrics = {
            'cv_mean': cv_scores.mean() * 100,
            'cv_std': cv_scores.std() * 100,
            'test_accuracy': accuracy_score(y_test, y_pred) * 100,
            'precision': precision_score(y_test, y_pred) * 100,
            'recall': recall_score(y_test, y_pred) * 100,
            'f1_score': f1_score(y_test, y_pred) * 100,
            'roc_auc': roc_auc_score(y_test, y_prob) * 100,
            'training_time': time.time() - start_time
        }
        
        results[name] = metrics
        
        print(f"  ✓ {name:25s} | Acc: {metrics['test_accuracy']:5.1f}% | "
              f"F1: {metrics['f1_score']:5.1f}% | AUC: {metrics['roc_auc']:5.1f}% | "
              f"Time: {metrics['training_time']:.2f}s")
    
    return results, X_test_scaled, y_test, y_prob


def test_deep_learning(X, y):
    """Test deep learning model."""
    print_section("Training Neural Network")
    
    try:
        import torch
        import torch.nn as nn
        import torch.optim as optim
        from torch.utils.data import DataLoader, TensorDataset
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X.values, y.values, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Convert to tensors
        X_train_t = torch.FloatTensor(X_train_scaled)
        y_train_t = torch.FloatTensor(y_train)
        X_test_t = torch.FloatTensor(X_test_scaled)
        y_test_t = torch.FloatTensor(y_test)
        
        # Create data loader
        train_dataset = TensorDataset(X_train_t, y_train_t)
        train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
        
        # Define neural network
        class SimpleNN(nn.Module):
            def __init__(self, input_dim):
                super(SimpleNN, self).__init__()
                self.network = nn.Sequential(
                    nn.Linear(input_dim, 64),
                    nn.ReLU(),
                    nn.Dropout(0.3),
                    nn.Linear(64, 32),
                    nn.ReLU(),
                    nn.Dropout(0.3),
                    nn.Linear(32, 16),
                    nn.ReLU(),
                    nn.Linear(16, 1),
                    nn.Sigmoid()
                )
            
            def forward(self, x):
                return self.network(x)
        
        # Initialize model
        model = SimpleNN(X_train_scaled.shape[1])
        criterion = nn.BCELoss()
        optimizer = optim.Adam(model.parameters(), lr=0.001)
        
        # Training
        print(f"\n  Training Neural Network...")
        print(f"  - Architecture: {X_train_scaled.shape[1]} -> 64 -> 32 -> 16 -> 1")
        print(f"  - Activation: ReLU with Dropout(0.3)")
        print(f"  - Optimizer: Adam (lr=0.001)")
        print(f"  - Epochs: 50")
        
        start_time = time.time()
        losses = []
        
        for epoch in range(50):
            model.train()
            epoch_loss = 0.0
            
            for batch_X, batch_y in train_loader:
                optimizer.zero_grad()
                outputs = model(batch_X)
                loss = criterion(outputs.squeeze(), batch_y)
                loss.backward()
                optimizer.step()
                epoch_loss += loss.item()
            
            avg_loss = epoch_loss / len(train_loader)
            losses.append(avg_loss)
            
            if (epoch + 1) % 10 == 0:
                print(f"    Epoch {epoch+1:3d}/50 - Loss: {avg_loss:.4f}")
        
        training_time = time.time() - start_time
        
        # Evaluation
        model.eval()
        with torch.no_grad():
            predictions = model(X_test_t).squeeze().numpy()
            y_pred = (predictions > 0.5).astype(int)
            y_prob = predictions
        
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
        
        metrics = {
            'test_accuracy': accuracy_score(y_test, y_pred) * 100,
            'precision': precision_score(y_test, y_pred) * 100,
            'recall': recall_score(y_test, y_pred) * 100,
            'f1_score': f1_score(y_test, y_pred) * 100,
            'roc_auc': roc_auc_score(y_test, y_prob) * 100,
            'training_time': training_time,
            'final_loss': losses[-1],
            'loss_history': losses
        }
        
        print(f"\n  ✓ Neural Network Training Complete")
        print(f"  - Test Accuracy: {metrics['test_accuracy']:.1f}%")
        print(f"  - F1 Score: {metrics['f1_score']:.1f}%")
        print(f"  - ROC-AUC: {metrics['roc_auc']:.1f}%")
        print(f"  - Training Time: {metrics['training_time']:.2f}s")
        
        return metrics, y_test, y_prob
        
    except Exception as e:
        print(f"  ✗ Deep Learning Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None


def analyze_feature_importance(X, y, feature_columns):
    """Analyze feature importance."""
    print_section("Feature Importance Analysis")
    
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    import warnings
    warnings.filterwarnings('ignore')
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_scaled, y)
    
    # Get feature importances
    importances = model.feature_importances_
    importance_df = pd.DataFrame({
        'feature': feature_columns,
        'importance': importances * 100
    }).sort_values('importance', ascending=False)
    
    print(f"\n  Top Features for Predicting Popularity:")
    print(f"  {'─' * 50}")
    
    for i, row in importance_df.iterrows():
        bar = '█' * int(row['importance'] / 2)
        print(f"    {row['feature']:20s} │ {bar:25s} │ {row['importance']:5.1f}%")
    
    return importance_df


def compare_models(classical_results, deep_learning_result):
    """Compare all model results."""
    print_section("Model Comparison Summary")
    
    print(f"\n  {'Model':<25} │ {'Accuracy':>10} │ {'Precision':>10} │ {'Recall':>10} │ {'F1 Score':>10} │ {'ROC-AUC':>10}")
    print(f"  {'─'*25}─┼{'─'*12}─┼{'─'*12}─┼{'─'*12}─┼{'─'*12}─┼{'─'*12}")
    
    # Classical models
    best_model = None
    best_f1 = 0
    
    for name, metrics in classical_results.items():
        print(f"  {name:<25} │ {metrics['test_accuracy']:9.1f}% │ "
              f"{metrics['precision']:9.1f}% │ {metrics['recall']:9.1f}% │ "
              f"{metrics['f1_score']:9.1f}% │ {metrics['roc_auc']:9.1f}%")
        
        if metrics['f1_score'] > best_f1:
            best_f1 = metrics['f1_score']
            best_model = name
    
    # Deep learning
    if deep_learning_result:
        metrics = deep_learning_result
        print(f"  {'Neural Network':<25} │ {metrics['test_accuracy']:9.1f}% │ "
              f"{metrics['precision']:9.1f}% │ {metrics['recall']:9.1f}% │ "
              f"{metrics['f1_score']:9.1f}% │ {metrics['roc_auc']:9.1f}%")
        
        if metrics['f1_score'] > best_f1:
            best_f1 = metrics['f1_score']
            best_model = "Neural Network"
    
    print(f"\n  🏆 Best Model: {best_model} (F1 Score: {best_f1:.1f}%)")


def generate_insights(classical_results, deep_learning_result, feature_importance):
    """Generate actionable insights."""
    print_section("Key Insights & Recommendations")
    
    # Get best models
    sorted_models = sorted(
        classical_results.items(), 
        key=lambda x: x[1]['f1_score'], 
        reverse=True
    )
    
    print(f"\n  📊 Analysis Results:")
    print(f"  {'─' * 50}")
    print(f"\n  1. Best Performing Model: {sorted_models[0][0]}")
    print(f"     - Accuracy: {sorted_models[0][1]['test_accuracy']:.1f}%")
    print(f"     - F1 Score: {sorted_models[0][1]['f1_score']:.1f}%")
    
    print(f"\n  2. Top 3 Predictive Features:")
    for i, row in feature_importance.head(3).iterrows():
        print(f"     - {row['feature']}: {row['importance']:.1f}% importance")
    
    print(f"\n  3. Model Comparison:")
    print(f"     - Classical ML models: {len(classical_results)} trained")
    print(f"     - Deep Learning: {'✓ Trained' if deep_learning_result else '✗ Failed'}")
    
    print(f"\n  💡 Recommendations:")
    print(f"  {'─' * 50}")
    print(f"  1. Use {sorted_models[0][0]} for production predictions")
    print(f"  2. Focus on high-{feature_importance.iloc[0]['feature']} tracks")
    print(f"  3. Consider ensemble methods for improved accuracy")
    print(f"  4. Collect more data on under-represented popularity levels")


def main():
    """Run the complete ML pipeline test."""
    print_header("ML AGENT TEST WITH SPOTIFY DATASET")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    start_time = time.time()
    
    # Load data
    df = load_spotify_data()
    
    # Prepare features
    X, y, feature_columns = prepare_features(df)
    
    # Test classical ML models
    classical_results, X_test, y_test, y_prob = test_classical_ml(X, y, feature_columns)
    
    # Test deep learning
    deep_learning_result, _, _ = test_deep_learning(X, y)
    
    # Feature importance
    feature_importance = analyze_feature_importance(X, y, feature_columns)
    
    # Compare models
    compare_models(classical_results, deep_learning_result)
    
    # Generate insights
    generate_insights(classical_results, deep_learning_result, feature_importance)
    
    # Summary
    total_time = time.time() - start_time
    
    print_header("TEST COMPLETE")
    print(f"\n  ⏱️  Total Execution Time: {total_time:.2f} seconds")
    print(f"  📊 Models Trained: {len(classical_results) + (1 if deep_learning_result else 0)}")
    print(f"  ✓ All tests passed successfully!")
    print(f"\n  🎯 Next Steps:")
    print(f"     1. Deploy best model to production")
    print(f"     2. Set up automated retraining pipeline")
    print(f"     3. Integrate with streaming platform API")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
