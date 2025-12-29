"""
Deep Learning Module for DigiSF AutoDS Agent
=============================================
This module provides neural network training capabilities using PyTorch.
Supports tabular data classification and regression tasks with automatic
architecture selection and training.

Author: MiniMax Agent
Version: 1.0.0
"""

import json
import logging
import os
import sys
import warnings
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config import load_settings

warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)


@dataclass
class TrainingConfig:
    """Configuration for neural network training."""
    hidden_layers: List[int] = field(default_factory=lambda: [128, 64, 32])
    activation: str = "ReLU"
    dropout_rate: float = 0.3
    learning_rate: float = 0.001
    batch_size: int = 32
    epochs: int = 100
    early_stopping_patience: int = 10
    validation_split: float = 0.2
    random_seed: int = 42


@dataclass
class TrainingResult:
    """Results from neural network training."""
    model_path: str
    training_history: Dict[str, List[float]]
    final_metrics: Dict[str, float]
    architecture_summary: str
    feature_importance: Dict[str, float]
    predictions: np.ndarray
    confusion_matrix: Optional[np.ndarray] = None
    roc_curve_data: Optional[Dict[str, Any]] = None


class TabularNeuralNetwork(nn.Module):
    """
    Neural Network for Tabular Data.
    
    Automatically adapts to input features and task type
    (classification or regression).
    """
    
    def __init__(self, input_dim: int, output_dim: int, config: TrainingConfig, task_type: str = "classification"):
        super(TabularNeuralNetwork, self).__init__()
        
        self.task_type = task_type
        self.input_dim = input_dim
        
        # Build layers dynamically based on config
        layers = []
        prev_dim = input_dim
        
        for hidden_dim in config.hidden_layers:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                self._get_activation(config.activation),
                nn.Dropout(config.dropout_rate)
            ])
            prev_dim = hidden_dim
        
        # Output layer
        if task_type == "classification":
            if output_dim == 2:
                layers.append(nn.Linear(prev_dim, 1))
                self.output_activation = nn.Sigmoid()
            else:
                layers.append(nn.Linear(prev_dim, output_dim))
                self.output_activation = nn.LogSoftmax(dim=1)
        else:
            layers.append(nn.Linear(prev_dim, 1))
            self.output_activation = None
        
        self.network = nn.Sequential(*layers)
        
        # Initialize weights
        self._init_weights()
    
    def _get_activation(self, activation_name: str) -> nn.Module:
        """Get activation function by name."""
        activations = {
            "ReLU": nn.ReLU(),
            "LeakyReLU": nn.LeakyReLU(0.1),
            "ELU": nn.ELU(),
            "SELU": nn.SELU(),
            "Tanh": nn.Tanh(),
            "Sigmoid": nn.Sigmoid()
        }
        return activations.get(activation_name, nn.ReLU())
    
    def _init_weights(self):
        """Initialize network weights using Xavier initialization."""
        for module in self.network:
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                nn.init.zeros_(module.bias)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.network(x)
        if self.output_activation is not None and self.task_type == "classification":
            x = self.output_activation(x)
        return x
    
    def predict_proba(self, x: torch.Tensor) -> np.ndarray:
        """Get probability predictions for classification."""
        self.eval()
        with torch.no_grad():
            if self.task_type == "classification":
                prob = torch.sigmoid(self(x)).numpy()
                return np.hstack([1 - prob, prob])
            else:
                return self(x).numpy().flatten()
    
    def predict(self, x: torch.Tensor) -> np.ndarray:
        """Get class/regression predictions."""
        self.eval()
        with torch.no_grad():
            if self.task_type == "classification":
                if self.output_activation is not None and "LogSoftmax" in str(type(self.output_activation)):
                    prob = torch.exp(self(x))
                    return torch.argmax(prob, dim=1).numpy()
                else:
                    return (torch.sigmoid(self(x)) > 0.5).long().numpy().flatten()
            else:
                return self(x).numpy().flatten()


class DeepLearningTools:
    """
    High-level interface for deep learning operations.
    
    Provides automated neural network training for tabular data
    with preprocessing, training, and evaluation.
    """
    
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.settings = load_settings()
        logger.info(f"Deep Learning tools initialized on device: {self.device}")
    
    def preprocess_data(
        self,
        data: pd.DataFrame,
        target_column: str,
        exclude_columns: Optional[List[str]] = None
    ) -> Tuple[np.ndarray, np.ndarray, LabelEncoder, StandardScaler, Dict]:
        """
        Preprocess tabular data for neural network training.
        
        Handles:
        - Missing value imputation
        - Categorical encoding
        - Numerical scaling
        - Feature selection
        """
        exclude_columns = exclude_columns or []
        
        # Make a copy
        df = data.copy()
        
        # Separate features and target
        if target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' not found in data")
        
        y = df[target_column].values
        df = df.drop(columns=[target_column] + [c for c in exclude_columns if c in df.columns])
        
        # Identify column types
        numerical_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        # Store feature names
        feature_names = []
        
        # Process numerical columns
        numerical_data = df[numerical_cols].values.astype(np.float32)
        
        # Impute missing values with median
        from sklearn.impute import SimpleImputer
        imputer = SimpleImputer(strategy='median')
        numerical_data = imputer.fit_transform(numerical_data)
        
        # Scale numerical features
        scaler = StandardScaler()
        numerical_data = scaler.fit_transform(numerical_data)
        
        feature_names.extend(numerical_cols)
        
        # Process categorical columns
        label_encoders = {}
        categorical_data = []
        
        for col in categorical_cols:
            le = LabelEncoder()
            # Handle missing values
            col_data = df[col].fillna('Unknown').astype(str)
            encoded = le.fit_transform(col_data)
            categorical_data.append(encoded.reshape(-1, 1))
            label_encoders[col] = le
            feature_names.append(col)
        
        # Combine features
        if categorical_data:
            categorical_data = np.hstack(categorical_data)
            # One-hot encode
            from sklearn.preprocessing import OneHotEncoder
            ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
            categorical_data = ohe.fit_transform(categorical_data)
            X = np.hstack([numerical_data, categorical_data])
        else:
            X = numerical_data
        
        # Encode target
        target_encoder = None  # Initialize for regression tasks
        if y.dtype == 'object' or y.dtype.name == 'category':
            target_encoder = LabelEncoder()
            y = target_encoder.fit_transform(y.astype(str))
            task_type = "classification"
        else:
            task_type = "regression"
        
        # Store preprocessing info
        preprocessing_info = {
            'numerical_cols': numerical_cols,
            'categorical_cols': categorical_cols,
            'feature_names': feature_names,
            'n_features': X.shape[1],
            'task_type': task_type,
            'n_classes': len(np.unique(y)) if task_type == "classification" else 1,
            'imputer': imputer,
            'scaler': scaler,
            'label_encoders': label_encoders,
            'target_encoder': target_encoder if task_type == "classification" else None
        }
        
        return X, y, target_encoder, scaler, preprocessing_info
    
    def train_neural_network(
        self,
        data: pd.DataFrame,
        target_column: str,
        config: Optional[TrainingConfig] = None,
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Train a neural network on tabular data.
        
        This is the main entry point for deep learning operations.
        Automatically handles preprocessing, architecture selection,
        training, and evaluation.
        
        Args:
            data: Input DataFrame
            target_column: Name of target variable
            config: Training configuration (optional)
            output_dir: Directory to save model and results
        
        Returns:
            Dictionary containing training results and artifacts
        """
        logger.info(f"Starting neural network training for target: {target_column}")
        
        # Default config if not provided
        if config is None:
            config = TrainingConfig()
        
        # Create output directory
        if output_dir is None:
            output_dir = f"models/neural_network_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        try:
            # Preprocess data
            logger.info("Preprocessing data...")
            X, y, target_encoder, scaler, preprocessing_info = self.preprocess_data(
                data, target_column
            )
            
            task_type = preprocessing_info['task_type']
            n_classes = preprocessing_info['n_classes']
            
            logger.info(f"Task type: {task_type}, Classes: {n_classes}")
            logger.info(f"Input features: {X.shape[1]}")
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=config.validation_split,
                random_state=config.random_seed, stratify=(y if task_type == "classification" else None)
            )
            
            # Convert to tensors
            X_train_t = torch.FloatTensor(X_train).to(self.device)
            y_train_t = torch.FloatTensor(y_train).to(self.device)
            X_test_t = torch.FloatTensor(X_test).to(self.device)
            y_test_t = torch.FloatTensor(y_test).to(self.device)
            
            # Create data loaders
            train_dataset = TensorDataset(X_train_t, y_train_t)
            train_loader = DataLoader(
                train_dataset, batch_size=config.batch_size, shuffle=True
            )
            
            # Initialize model
            model = TabularNeuralNetwork(
                input_dim=X.shape[1],
                output_dim=n_classes,
                config=config,
                task_type=task_type
            ).to(self.device)
            
            logger.info(f"Model architecture:\n{model}")
            
            # Loss function
            if task_type == "classification":
                if n_classes == 2:
                    criterion = nn.BCELoss()
                else:
                    criterion = nn.CrossEntropyLoss()
            else:
                criterion = nn.MSELoss()
            
            # Optimizer
            optimizer = optim.Adam(
                model.parameters(), lr=config.learning_rate, weight_decay=1e-5
            )
            
            # Learning rate scheduler
            scheduler = optim.lr_scheduler.ReduceLROnPlateau(
                optimizer, mode='min', factor=0.5, patience=5
            )
            
            # Training loop
            history = {
                'train_loss': [],
                'val_loss': [],
                'val_accuracy': [] if task_type == "classification" else []
            }
            
            best_val_loss = float('inf')
            patience_counter = 0
            best_model_state = None
            
            logger.info("Starting training...")
            
            for epoch in range(config.epochs):
                # Training phase
                model.train()
                train_loss = 0.0
                
                for batch_X, batch_y in train_loader:
                    optimizer.zero_grad()
                    outputs = model(batch_X)
                    
                    if task_type == "classification" and n_classes == 2:
                        loss = criterion(outputs.squeeze(), batch_y)
                    elif task_type == "classification":
                        loss = criterion(outputs, batch_y.long())
                    else:
                        loss = criterion(outputs.squeeze(), batch_y)
                    
                    loss.backward()
                    optimizer.step()
                    train_loss += loss.item()
                
                train_loss /= len(train_loader)
                history['train_loss'].append(train_loss)
                
                # Validation phase
                model.eval()
                with torch.no_grad():
                    val_outputs = model(X_test_t)
                    
                    if task_type == "classification" and n_classes == 2:
                        val_loss = criterion(val_outputs.squeeze(), y_test_t).item()
                        val_pred = (val_outputs.squeeze() > 0.5).cpu().numpy()
                        val_acc = np.mean(val_pred == y_test) * 100
                    elif task_type == "classification":
                        val_loss = criterion(val_outputs, y_test_t.long()).item()
                        val_pred = torch.argmax(val_outputs, dim=1).cpu().numpy()
                        val_acc = np.mean(val_pred == y_test) * 100
                    else:
                        val_loss = criterion(val_outputs.squeeze(), y_test_t).item()
                        val_pred = val_outputs.squeeze().cpu().numpy()
                        val_acc = np.sqrt(np.mean((val_pred - y_test) ** 2))  # RMSE
                    
                    history['val_loss'].append(val_loss)
                    if task_type == "classification":
                        history['val_accuracy'].append(val_acc)
                
                # Learning rate scheduling
                scheduler.step(val_loss)
                
                # Early stopping
                if val_loss < best_val_loss:
                    best_val_loss = val_loss
                    patience_counter = 0
                    best_model_state = model.state_dict().copy()
                else:
                    patience_counter += 1
                
                if (epoch + 1) % 10 == 0:
                    logger.info(
                        f"Epoch {epoch+1}/{config.epochs} - "
                        f"Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}"
                        + (f", Val Acc: {val_acc:.2f}%" if task_type == "classification" else f", RMSE: {val_acc:.4f}")
                    )
                
                if patience_counter >= config.early_stopping_patience:
                    logger.info(f"Early stopping at epoch {epoch+1}")
                    break
            
            # Load best model
            if best_model_state is not None:
                model.load_state_dict(best_model_state)
            
            # Final evaluation
            model.eval()
            with torch.no_grad():
                predictions = model.predict(X_test_t)
                probabilities = model.predict_proba(X_test_t) if task_type == "classification" else None
            
            # Calculate final metrics
            if task_type == "classification":
                from sklearn.metrics import (
                    accuracy_score, precision_score, recall_score, f1_score,
                    classification_report, confusion_matrix, roc_auc_score
                )
                
                final_metrics = {
                    'accuracy': accuracy_score(y_test, predictions) * 100,
                    'precision': precision_score(y_test, predictions, average='weighted', zero_division=0) * 100,
                    'recall': recall_score(y_test, predictions, average='weighted', zero_division=0) * 100,
                    'f1_score': f1_score(y_test, predictions, average='weighted', zero_division=0) * 100
                }
                
                if n_classes == 2:
                    final_metrics['roc_auc'] = roc_auc_score(y_test, probabilities[:, 1]) * 100
                
                # Confusion matrix
                conf_matrix = confusion_matrix(y_test, predictions)
                
                # ROC curve data
                if n_classes == 2:
                    fpr, tpr, _ = self._calculate_roc_curve(y_test, probabilities[:, 1])
                    roc_curve_data = {'fpr': fpr.tolist(), 'tpr': tpr.tolist()}
                else:
                    roc_curve_data = None
                
            else:
                from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
                
                final_metrics = {
                    'mse': mean_squared_error(y_test, predictions),
                    'rmse': np.sqrt(mean_squared_error(y_test, predictions)),
                    'mae': mean_absolute_error(y_test, predictions),
                    'r2': r2_score(y_test, predictions) * 100
                }
                conf_matrix = None
                roc_curve_data = None
            
            # Feature importance (using perturbation method)
            feature_importance = self._calculate_feature_importance(
                model, X_test, preprocessing_info['feature_names']
            )
            
            # Save model
            model_path = os.path.join(output_dir, "model.pth")
            torch.save({
                'model_state_dict': model.state_dict(),
                'config': config,
                'preprocessing_info': preprocessing_info,
                'input_dim': X.shape[1],
                'output_dim': n_classes,
                'task_type': task_type
            }, model_path)
            
            # Save training history
            history_path = os.path.join(output_dir, "training_history.json")
            with open(history_path, 'w') as f:
                json.dump(history, f, indent=2)
            
            # Save results summary
            result = {
                'status': 'success',
                'task_type': task_type,
                'model_path': model_path,
                'training_history': history,
                'final_metrics': final_metrics,
                'feature_importance': feature_importance,
                'predictions': predictions.tolist(),
                'confusion_matrix': conf_matrix.tolist() if conf_matrix is not None else None,
                'roc_curve_data': roc_curve_data,
                'preprocessing_info': preprocessing_info,
                'config': {
                    'hidden_layers': config.hidden_layers,
                    'activation': config.activation,
                    'dropout_rate': config.dropout_rate,
                    'learning_rate': config.learning_rate,
                    'epochs': len(history['train_loss'])
                },
                'message': 'Neural network trained successfully'
            }
            
            logger.info(f"Training completed. Final metrics: {final_metrics}")
            return result
            
        except Exception as e:
            logger.error(f"Training failed: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'message': 'Neural network training failed'
            }
    
    def _calculate_roc_curve(self, y_true: np.ndarray, y_prob: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Any]:
        """Calculate ROC curve data."""
        from sklearn.metrics import roc_curve
        fpr, tpr, thresholds = roc_curve(y_true, y_prob)
        return fpr, tpr, thresholds
    
    def _calculate_feature_importance(
        self, model: nn.Module, X: np.ndarray, feature_names: List[str]
    ) -> Dict[str, float]:
        """
        Calculate feature importance using perturbation method.
        
        Measures how much each feature's perturbation affects predictions.
        """
        model.eval()
        X_tensor = torch.FloatTensor(X[:100]).to(self.device)  # Use subset for speed
        
        # Get baseline predictions
        with torch.no_grad():
            baseline = model(X_tensor).cpu().numpy()
        
        importance = {}
        
        for i, name in enumerate(feature_names):
            if i >= X.shape[1]:
                break
            
            # Perturb feature
            X_perturbed = X_tensor.clone()
            noise = torch.randn_like(X_perturbed[:, i]) * X_tensor[:, i].std()
            X_perturbed[:, i] += noise
            
            # Get new predictions
            with torch.no_grad():
                perturbed = model(X_perturbed).cpu().numpy()
            
            # Calculate importance as change in prediction
            change = np.mean(np.abs(perturbed - baseline))
            importance[name] = float(change)
        
        # Normalize
        total = sum(importance.values())
        if total > 0:
            importance = {k: v / total * 100 for k, v in importance.items()}
        
        # Sort by importance
        importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))
        
        return importance
    
    def load_model(self, model_path: str) -> Tuple[TabularNeuralNetwork, Dict]:
        """Load a trained model from disk."""
        checkpoint = torch.load(model_path, map_location=self.device)
        
        # Recreate model
        config = TrainingConfig(
            hidden_layers=checkpoint.get('config', {}).get('hidden_layers', [128, 64, 32]),
            activation=checkpoint.get('config', {}).get('activation', 'ReLU'),
            dropout_rate=checkpoint.get('config', {}).get('dropout_rate', 0.3)
        )
        
        model = TabularNeuralNetwork(
            input_dim=checkpoint['input_dim'],
            output_dim=checkpoint['output_dim'],
            config=config,
            task_type=checkpoint['task_type']
        ).to(self.device)
        
        model.load_state_dict(checkpoint['model_state_dict'])
        model.eval()
        
        return model, checkpoint['preprocessing_info']
    
    def predict(
        self,
        model_path: str,
        data: pd.DataFrame,
        exclude_columns: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Make predictions using a trained model.
        
        Args:
            model_path: Path to saved model
            data: New data for prediction
            exclude_columns: Columns to exclude from features
        
        Returns:
            Dictionary with predictions and probabilities
        """
        model, preprocessing_info = self.load_model(model_path)
        
        # Preprocess new data
        X, _, _, scaler, _ = self.preprocess_data(
            data, preprocessing_info['target_column'], exclude_columns
        )
        
        # Make predictions
        model.eval()
        with torch.no_grad():
            X_tensor = torch.FloatTensor(X).to(self.device)
            predictions = model.predict(X_tensor)
            probabilities = model.predict_proba(X_tensor) if preprocessing_info['task_type'] == "classification" else None
        
        result = {
            'predictions': predictions.tolist(),
            'task_type': preprocessing_info['task_type']
        }
        
        if probabilities is not None:
            result['probabilities'] = probabilities.tolist()
        
        return result


# Convenience function for agent integration
def run_deep_learning_analysis(
    data: pd.DataFrame,
    target_column: str,
    hidden_layers: Optional[List[int]] = None,
    epochs: int = 100,
    learning_rate: float = 0.001
) -> Dict[str, Any]:
    """
    Convenience function for running deep learning analysis.
    
    This is the main entry point for the agent to call deep learning operations.
    """
    config = TrainingConfig(
        hidden_layers=hidden_layers or [128, 64, 32],
        epochs=epochs,
        learning_rate=learning_rate
    )
    
    dl_tools = DeepLearningTools()
    return dl_tools.train_neural_network(data, target_column, config)
