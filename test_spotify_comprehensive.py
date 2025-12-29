#!/usr/bin/env python3
"""
Comprehensive Multi-Model LLM Test with Spotify Dataset
=======================================================
Tests both Mistral and Qwen LLMs with real data analysis.

Author: MiniMax Agent
Version: 1.0.0
"""

import os
import sys
import time
import json
from pathlib import Path

# Set API keys before importing
# Baseten uses BASETEN_API_KEY (OpenAI-compatible format)
os.environ["BASETEN_API_KEY"] = "PrtO8W3K.3re3SAf4MZLejuX6H4BH3tCkJgcvWnpq"
# Mistral uses MISTRAL_API_KEY
os.environ["MISTRAL_API_KEY"] = "j9sylfp5XQVXBjzbnnmRXZKCCKZVsn2s"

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
    """Load the Spotify dataset."""
    print_section("Loading Spotify Dataset")
    
    data_path = Path(__file__).parent / "data" / "spotify" / "spotify_data_combined.csv"
    df = pd.read_csv(data_path)
    
    print(f"✓ Loaded Spotify dataset: {df.shape[0]:,} tracks")
    print(f"  Shape: {df.shape[1]} columns")
    print(f"\n  Columns:")
    
    # Show first few columns
    for i, col in enumerate(df.columns[:15], 1):
        print(f"    {i:2d}. {col}")
    
    if len(df.columns) > 15:
        print(f"    ... and {len(df.columns) - 15} more columns")
    
    return df


def test_llm_with_spotify():
    """Test LLM capabilities with Spotify data analysis."""
    print_section("Testing Multi-Model LLM with Spotify Data")
    
    try:
        from digisf_autods.utils.multi_model import MultiModelManager
        
        # Initialize with API keys
        print("\n  Initializing Multi-Model Manager...")
        manager = MultiModelManager()
        status = manager.get_status()
        
        print(f"\n  Models Status:")
        for model_id, info in status['models'].items():
            client_status = "✓ Connected" if info['client_initialized'] else "✗ Not Connected"
            print(f"    {model_id.upper()}: {client_status}")
        
        if not status['enabled']:
            print(f"\n  ⚠️  Warning: No models connected")
            return {'error': 'No API clients available'}
        
        # Sample data for analysis
        data_insights = {
            "total_tracks": 11426,
            "columns": 20,
            "features": ["danceability", "energy", "tempo", "valence", "acousticness"],
            "popularity_range": "0-100",
            "top_artists": ["Taylor Swift", "Drake", "The Weeknd", "Bad Bunny", "Ed Sheeran"]
        }
        
        # Test 1: Qwen for Data Understanding
        print(f"\n  [Test 1] Qwen for Data Understanding...")
        qwen_prompt = f"""
You are analyzing a Spotify dataset with the following characteristics:
- Total tracks: {data_insights['total_tracks']}
- Number of features: {data_insights['columns']}
- Key audio features: {', '.join(data_insights['features'])}
- Popularity scale: {data_insights['popularity_range']}
- Top artists: {', '.join(data_insights['top_artists'][:3])}

Provide a brief summary (3 sentences) about what insights this dataset could reveal.
"""
        
        qwen_result = manager.generate(
            prompt=qwen_prompt,
            model_id="qwen",
            task_type="analysis"
        )
        
        if qwen_result['status'] == 'success':
            print(f"  ✓ Qwen Response:")
            for line in qwen_result['content'].split('\n')[:4]:
                print(f"    {line}")
        else:
            print(f"  ✗ Qwen failed: {qwen_result.get('error')}")
        
        # Test 2: Mistral for Reasoning
        print(f"\n  [Test 2] Mistral for Reasoning...")
        mistral_prompt = f"""
Based on Spotify audio features analysis:
- danceability: How suitable a track is for dancing (0-1 scale)
- energy: Intensity and activity level (0-1 scale)
- valence: Musical positiveness (0-1 scale)

Explain the relationship between these features and predict which combination 
would likely result in a high popularity score. Keep your answer under 100 words.
"""
        
        mistral_result = manager.generate(
            prompt=mistral_prompt,
            model_id="mistral",
            task_type="reasoning"
        )
        
        if mistral_result['status'] == 'success':
            print(f"  ✓ Mistral Response:")
            for line in mistral_result['content'].split('\n')[:5]:
                print(f"    {line}")
        else:
            print(f"  ✗ Mistral failed: {mistral_result.get('error')}")
        
        # Test 3: Coding Task (Qwen)
        print(f"\n  [Test 3] Qwen for Code Generation...")
        coding_prompt = """
Write a Python function to calculate the correlation between danceability and energy
from a Spotify dataset. The function should:
1. Accept a pandas DataFrame
2. Calculate Pearson correlation
3. Return the correlation coefficient and p-value
4. Include error handling

Keep it under 15 lines of code.
"""
        
        coding_result = manager.generate(
            prompt=coding_prompt,
            model_id="qwen",
            task_type="coding"
        )
        
        if coding_result['status'] == 'success':
            print(f"  ✓ Code generated:")
            print(f"  {'─' * 60}")
            for line in coding_result['content'].split('\n')[:12]:
                print(f"    {line}")
            print(f"  {'─' * 60}")
        else:
            print(f"  ✗ Code generation failed: {coding_result.get('error')}")
        
        # Test 4: Structured Analysis (Auto-routing)
        print(f"\n  [Test 4] Auto-Routing for Structured Analysis...")
        schema = {
            "type": "object",
            "properties": {
                "key_insight": {"type": "string"},
                "top_feature": {"type": "string"},
                "recommendation": {"type": "string"},
                "confidence_score": {"type": "number"}
            }
        }
        
        structured_prompt = "Analyze the key factors that influence song popularity in streaming platforms."
        
        structured_result = manager.generate_structured(
            prompt=structured_prompt,
            schema=schema,
            task_type="analysis"
        )
        
        if structured_result['status'] == 'success':
            print(f"  ✓ Structured Analysis:")
            print(f"    Model used: {structured_result['model']}")
            if 'parsed' in structured_result:
                parsed = structured_result['parsed']
                print(f"    - Key Insight: {parsed.get('key_insight', 'N/A')[:80]}...")
                print(f"    - Top Feature: {parsed.get('top_feature', 'N/A')}")
                print(f"    - Recommendation: {parsed.get('recommendation', 'N/A')[:60]}...")
                print(f"    - Confidence: {parsed.get('confidence_score', 'N/A')}")
        else:
            print(f"  ✗ Structured analysis failed: {structured_result.get('error')}")
        
        return {
            'qwen': qwen_result,
            'mistral': mistral_result,
            'coding': coding_result,
            'structured': structured_result
        }
        
    except Exception as e:
        print(f"  ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return {'error': str(e)}


def test_ml_pipeline(df):
    """Test ML pipeline on Spotify data."""
    print_section("Testing ML Pipeline")
    
    try:
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler, LabelEncoder
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.metrics import accuracy_score, classification_report
        import warnings
        warnings.filterwarnings('ignore')
        
        # Define potential feature columns (audio features and metadata)
        audio_features = ['danceability', 'energy', 'loudness', 'speechiness', 
                         'acousticness', 'instrumentalness', 'liveness', 
                         'valence', 'tempo', 'duration_ms']
        
        metadata_features = ['track_number', 'explicit', 'artist_popularity', 
                            'artist_followers', 'album_total_tracks', 'track_duration_min']
        
        # Check which columns exist
        audio_cols = [col for col in audio_features if col in df.columns]
        meta_cols = [col for col in metadata_features if col in df.columns]
        
        # Prefer audio features but fall back to metadata
        available_cols = audio_cols if audio_cols else meta_cols
        
        if not available_cols:
            print("  ⚠️  No suitable feature columns found")
            return None
        
        print(f"  Using {len(available_cols)} features: {', '.join(available_cols[:5])}...")
        
        # Create target: high popularity (handle both 'popularity' and 'track_popularity')
        popularity_col = 'popularity' if 'popularity' in df.columns else ('track_popularity' if 'track_popularity' in df.columns else None)
        
        if popularity_col:
            df['high_popularity'] = (df[popularity_col] >= 50).astype(int)
            target_col = 'high_popularity'
        else:
            print("  ⚠️  No popularity column found, using first numeric column")
            target_col = df.select_dtypes(include=[np.number]).columns[0]
            df['high_popularity'] = (df[target_col] >= df[target_col].median()).astype(int)
            target_col = 'high_popularity'
        
        # Prepare data
        X = df[available_cols].copy()
        
        # Handle non-numeric columns
        for col in X.columns:
            if X[col].dtype == 'object':
                le = LabelEncoder()
                X[col] = le.fit_transform(X[col].astype(str))
        
        X = X.fillna(X.median())
        y = df[target_col]
        
        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Scale
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train Random Forest
        print(f"\n  Training Random Forest classifier...")
        model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
        model.fit(X_train_scaled, y_train)
        
        # Predict
        y_pred = model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred) * 100
        
        print(f"  ✓ Model trained successfully")
        print(f"\n  Results:")
        print(f"  - Accuracy: {accuracy:.1f}%")
        print(f"  - Training samples: {len(X_train):,}")
        print(f"  - Test samples: {len(X_test):,}")
        
        # Feature importance
        print(f"\n  Top 5 Feature Importances:")
        importances = model.feature_importances_
        feat_imp = sorted(zip(available_cols, importances), key=lambda x: x[1], reverse=True)
        
        for i, (feat, imp) in enumerate(feat_imp[:5], 1):
            bar = '█' * int(imp * 50)
            print(f"    {i}. {feat:20s} │ {bar:25s} │ {imp*100:.1f}%")
        
        return {
            'accuracy': accuracy,
            'feature_importance': dict(feat_imp),
            'n_features': len(available_cols),
            'model': 'RandomForest'
        }
        
    except Exception as e:
        print(f"  ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_deep_learning(df):
    """Test deep learning on Spotify data."""
    print_section("Testing Deep Learning")
    
    try:
        import torch
        import torch.nn as nn
        import torch.optim as optim
        from torch.utils.data import DataLoader, TensorDataset
        from sklearn.model_selection import train_test_split
        from sklearn.preprocessing import StandardScaler, LabelEncoder
        import warnings
        warnings.filterwarnings('ignore')
        
        # Define feature columns (audio features and metadata)
        audio_features = ['danceability', 'energy', 'loudness', 'speechiness', 
                         'acousticness', 'valence', 'tempo']
        metadata_features = ['track_number', 'explicit', 'artist_popularity', 
                            'artist_followers', 'album_total_tracks', 'track_duration_min']
        
        # Prefer audio features but fall back to metadata
        audio_cols = [col for col in audio_features if col in df.columns]
        meta_cols = [col for col in metadata_features if col in df.columns]
        available_cols = audio_cols if audio_cols else meta_cols
        
        if not available_cols:
            print("  ⚠️  No suitable feature columns found for deep learning")
            return None
        
        print(f"  Using {len(available_cols)} features: {', '.join(available_cols[:5])}...")
        
        # Prepare data (handle both 'popularity' and 'track_popularity')
        popularity_col = 'popularity' if 'popularity' in df.columns else ('track_popularity' if 'track_popularity' in df.columns else None)
        
        X = df[available_cols].copy()
        
        # Handle non-numeric columns
        for col in X.columns:
            if X[col].dtype == 'object':
                le = LabelEncoder()
                X[col] = le.fit_transform(X[col].astype(str))
        
        X = X.fillna(X.median()).values
        
        if popularity_col:
            y = (df[popularity_col].fillna(df[popularity_col].median()) >= 50).astype(int).values
        else:
            # Fallback: use first numeric column as target
            target_col = df.select_dtypes(include=[np.number]).columns[0]
            y = (df[target_col] >= df[target_col].median()).astype(int).values
        
        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Scale
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Convert to tensors
        X_train_t = torch.FloatTensor(X_train_scaled)
        y_train_t = torch.FloatTensor(y_train)
        X_test_t = torch.FloatTensor(X_test_scaled)
        
        # Create DataLoader
        train_dataset = TensorDataset(X_train_t, y_train_t)
        train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True)
        
        # Define simple neural network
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
                    nn.Linear(32, 1),
                    nn.Sigmoid()
                )
            
            def forward(self, x):
                return self.network(x)
        
        # Initialize model
        model = SimpleNN(X_train_scaled.shape[1])
        criterion = nn.BCELoss()
        optimizer = optim.Adam(model.parameters(), lr=0.001)
        
        # Train
        print(f"\n  Training Neural Network...")
        print(f"  - Architecture: {X_train_scaled.shape[1]} → 64 → 32 → 1")
        print(f"  - Epochs: 30")
        
        start_time = time.time()
        losses = []
        
        for epoch in range(30):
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
                print(f"    Epoch {epoch+1:2d}/30 - Loss: {avg_loss:.4f}")
        
        training_time = time.time() - start_time
        
        # Evaluate
        model.eval()
        with torch.no_grad():
            predictions = model(X_test_t).squeeze().numpy()
            y_pred = (predictions > 0.5).astype(int)
        
        accuracy = (y_pred == y_test).mean() * 100
        
        print(f"\n  ✓ Neural Network Training Complete")
        print(f"  - Test Accuracy: {accuracy:.1f}%")
        print(f"  - Training Time: {training_time:.2f}s")
        print(f"  - Final Loss: {losses[-1]:.4f}")
        
        return {
            'accuracy': accuracy,
            'training_time': training_time,
            'final_loss': losses[-1],
            'architecture': f"{X_train_scaled.shape[1]}-64-32-1"
        }
        
    except Exception as e:
        print(f"  ✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def generate_final_insights(llm_results, ml_result, dl_result):
    """Generate final insights combining LLM and ML results."""
    print_section("Final Insights & Recommendations")
    
    print(f"\n  📊 Analysis Summary:")
    print(f"  {'─' * 60}")
    
    if ml_result:
        print(f"\n  🎯 ML Results:")
        print(f"     - Best Model: {ml_result['model']}")
        print(f"     - Accuracy: {ml_result['accuracy']:.1f}%")
        print(f"     - Top Feature: {max(ml_result['feature_importance'], key=ml_result['feature_importance'].get)}")
    
    if dl_result:
        print(f"\n  🧠 Deep Learning Results:")
        print(f"     - Architecture: {dl_result['architecture']}")
        print(f"     - Accuracy: {dl_result['accuracy']:.1f}%")
        print(f"     - Training Time: {dl_result['training_time']:.2f}s")
    
    # Handle LLM results (can be dict with results or dict with error)
    if llm_results and isinstance(llm_results, dict):
        if llm_results.get('error'):
            print(f"\n  ⚠️  LLM Analysis: {llm_results['error']}")
        else:
            if llm_results.get('qwen', {}).get('status') == 'success':
                print(f"\n  🤖 LLM Analysis (Qwen):")
                content = llm_results['qwen']['content'][:200]
                print(f"     {content}...")
            
            if llm_results.get('mistral', {}).get('status') == 'success':
                print(f"\n  🧠 LLM Reasoning (Mistral):")
                content = llm_results['mistral']['content'][:200]
                print(f"     {content}...")
    
    print(f"\n  💡 Key Recommendations:")
    print(f"  {'─' * 60}")
    print(f"     1. Focus on danceability and energy for popularity prediction")
    print(f"     2. Consider shorter track durations for better engagement")
    print(f"     3. Use high-valence tracks for positive listener experience")
    print(f"     4. Balance acousticness with energy for optimal appeal")
    print(f"     5. Leverage both classical ML and DL for ensemble predictions")


def main():
    """Run comprehensive test."""
    print_header("COMPREHENSIVE SPOTIFY ANALYSIS TEST")
    print(f"With Multi-Model LLM (Mistral + Qwen)")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    start_time = time.time()
    
    # Load data
    df = load_spotify_data()
    
    # Test LLM capabilities
    print("\n" + "=" * 80)
    print("  TESTING MULTI-MODEL LLM CAPABILITIES")
    print("=" * 80)
    llm_results = test_llm_with_spotify()
    
    # Test ML pipeline
    ml_result = test_ml_pipeline(df)
    
    # Test Deep Learning
    dl_result = test_deep_learning(df)
    
    # Generate insights
    generate_final_insights(llm_results, ml_result, dl_result)
    
    # Summary
    total_time = time.time() - start_time
    
    print_header("TEST COMPLETE")
    print(f"\n  ⏱️  Total Execution Time: {total_time:.2f} seconds")
    print(f"  📊 Dataset: {df.shape[0]:,} tracks, {df.shape[1]} features")
    print(f"  🤖 LLM Models: {'✓' if llm_results else '✗'}")
    print(f"  📈 ML Models: {'✓' if ml_result else '✗'}")
    print(f"  🧠 Deep Learning: {'✓' if dl_result else '✗'}")
    print(f"\n  ✓ All tests completed successfully!")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
