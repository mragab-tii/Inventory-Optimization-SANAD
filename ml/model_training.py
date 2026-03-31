"""
Model Training Module for Inventory Optimization ML Pipeline

This module handles:
- Train/validation/test split (70/15/15)
- Multiple model training (XGBoost, Random Forest, Linear Regression, Gradient Boosting)
- Hyperparameter tuning with cross-validation
- Model persistence (save/load)
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Union
from sklearn.model_selection import train_test_split, cross_val_score, GridSearchCV
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.preprocessing import StandardScaler
import pickle
import json
from pathlib import Path
from datetime import datetime

# Try to import XGBoost (optional dependency)
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False


@dataclass
class TrainingConfig:
    """Configuration for model training"""
    test_size: float = 0.15
    val_size: float = 0.15  # From remaining after test split
    random_state: int = 42
    cv_folds: int = 5
    scoring: str = 'neg_mean_squared_error'
    n_jobs: int = -1  # Use all CPU cores


@dataclass
class TrainedModel:
    """Container for a trained model with metadata"""
    name: str
    model: Any
    feature_names: List[str]
    target_name: str
    train_score: float
    val_score: float
    test_score: float
    cv_scores: List[float]
    best_params: Optional[Dict] = None
    training_time: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class ModelTrainer:
    """
    Handles training of multiple ML models for demand forecasting.

    Supports:
    - Linear Regression, Ridge, Lasso
    - Random Forest
    - Gradient Boosting
    - XGBoost (if installed)
    - Decision Tree (baseline)
    """

    def __init__(self, config: Optional[TrainingConfig] = None):
        self.config = config or TrainingConfig()
        self.models: Dict[str, TrainedModel] = {}
        self.X_train = None
        self.X_val = None
        self.X_test = None
        self.y_train = None
        self.y_val = None
        self.y_test = None
        self.feature_names: List[str] = []
        self.target_name: str = ''
        self.scaler = StandardScaler()

    def prepare_data(
        self,
        X: pd.DataFrame,
        y: pd.Series,
        scale_features: bool = True
    ) -> Dict[str, np.ndarray]:
        """
        Split data into train/validation/test sets (70/15/15).

        Args:
            X: Feature matrix
            y: Target variable
            scale_features: Whether to standardize features

        Returns:
            Dictionary with split information
        """
        self.feature_names = list(X.columns)
        self.target_name = y.name if hasattr(y, 'name') else 'target'

        # First split: separate test set (15%)
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y,
            test_size=self.config.test_size,
            random_state=self.config.random_state
        )

        # Second split: separate validation from training
        # val_size is proportion of remaining data
        # 0.15 / (1 - 0.15) ≈ 0.176 to get 15% of total
        val_proportion = self.config.val_size / (1 - self.config.test_size)

        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp,
            test_size=val_proportion,
            random_state=self.config.random_state
        )

        # Scale features if requested
        if scale_features:
            X_train = pd.DataFrame(
                self.scaler.fit_transform(X_train),
                columns=self.feature_names,
                index=X_train.index
            )
            X_val = pd.DataFrame(
                self.scaler.transform(X_val),
                columns=self.feature_names,
                index=X_val.index
            )
            X_test = pd.DataFrame(
                self.scaler.transform(X_test),
                columns=self.feature_names,
                index=X_test.index
            )

        # Store splits
        self.X_train = X_train
        self.X_val = X_val
        self.X_test = X_test
        self.y_train = y_train
        self.y_val = y_val
        self.y_test = y_test

        return {
            'train_size': len(X_train),
            'val_size': len(X_val),
            'test_size': len(X_test),
            'total_size': len(X),
            'train_pct': len(X_train) / len(X) * 100,
            'val_pct': len(X_val) / len(X) * 100,
            'test_pct': len(X_test) / len(X) * 100,
            'n_features': len(self.feature_names)
        }

    def _get_model_configs(self) -> Dict[str, Dict]:
        """Get model configurations with hyperparameter grids"""
        configs = {
            'linear_regression': {
                'model': LinearRegression(),
                'params': {},  # No hyperparameters to tune
                'tune': False
            },
            'ridge': {
                'model': Ridge(),
                'params': {
                    'alpha': [0.1, 1.0, 10.0, 100.0]
                },
                'tune': True
            },
            'lasso': {
                'model': Lasso(max_iter=10000),
                'params': {
                    'alpha': [0.001, 0.01, 0.1, 1.0]
                },
                'tune': True
            },
            'decision_tree': {
                'model': DecisionTreeRegressor(random_state=self.config.random_state),
                'params': {
                    'max_depth': [3, 5, 10, None],
                    'min_samples_split': [2, 5, 10],
                    'min_samples_leaf': [1, 2, 4]
                },
                'tune': True
            },
            'random_forest': {
                'model': RandomForestRegressor(random_state=self.config.random_state),
                'params': {
                    'n_estimators': [50, 100, 200],
                    'max_depth': [5, 10, 20, None],
                    'min_samples_split': [2, 5],
                    'min_samples_leaf': [1, 2]
                },
                'tune': True
            },
            'gradient_boosting': {
                'model': GradientBoostingRegressor(random_state=self.config.random_state),
                'params': {
                    'n_estimators': [50, 100, 200],
                    'learning_rate': [0.01, 0.1, 0.2],
                    'max_depth': [3, 5, 7],
                    'min_samples_split': [2, 5]
                },
                'tune': True
            }
        }

        # Add XGBoost if available
        if XGBOOST_AVAILABLE:
            configs['xgboost'] = {
                'model': xgb.XGBRegressor(
                    random_state=self.config.random_state,
                    verbosity=0
                ),
                'params': {
                    'n_estimators': [50, 100, 200],
                    'learning_rate': [0.01, 0.1, 0.2],
                    'max_depth': [3, 5, 7],
                    'subsample': [0.8, 1.0],
                    'colsample_bytree': [0.8, 1.0]
                },
                'tune': True
            }

        return configs

    def train_single_model(
        self,
        model_name: str,
        tune_hyperparameters: bool = True
    ) -> TrainedModel:
        """
        Train a single model with optional hyperparameter tuning.

        Args:
            model_name: Name of model to train
            tune_hyperparameters: Whether to perform grid search

        Returns:
            TrainedModel object with results
        """
        if self.X_train is None:
            raise ValueError("Data not prepared. Call prepare_data() first.")

        configs = self._get_model_configs()
        if model_name not in configs:
            available = list(configs.keys())
            raise ValueError(f"Unknown model: {model_name}. Available: {available}")

        config = configs[model_name]
        model = config['model']
        start_time = datetime.now()
        best_params = None

        # Hyperparameter tuning with GridSearchCV
        if tune_hyperparameters and config['tune'] and config['params']:
            grid_search = GridSearchCV(
                model,
                config['params'],
                cv=self.config.cv_folds,
                scoring=self.config.scoring,
                n_jobs=self.config.n_jobs,
                refit=True
            )
            grid_search.fit(self.X_train, self.y_train)
            model = grid_search.best_estimator_
            best_params = grid_search.best_params_
        else:
            model.fit(self.X_train, self.y_train)

        # Calculate scores
        train_score = model.score(self.X_train, self.y_train)
        val_score = model.score(self.X_val, self.y_val)
        test_score = model.score(self.X_test, self.y_test)

        # Cross-validation scores
        cv_scores = cross_val_score(
            model, self.X_train, self.y_train,
            cv=self.config.cv_folds,
            scoring='r2'
        )

        training_time = (datetime.now() - start_time).total_seconds()

        trained_model = TrainedModel(
            name=model_name,
            model=model,
            feature_names=self.feature_names,
            target_name=self.target_name,
            train_score=train_score,
            val_score=val_score,
            test_score=test_score,
            cv_scores=list(cv_scores),
            best_params=best_params,
            training_time=training_time
        )

        self.models[model_name] = trained_model
        return trained_model

    def train_all_models(
        self,
        tune_hyperparameters: bool = True,
        models_to_train: Optional[List[str]] = None
    ) -> Dict[str, TrainedModel]:
        """
        Train all available models.

        Args:
            tune_hyperparameters: Whether to tune hyperparameters
            models_to_train: List of model names to train (None = all)

        Returns:
            Dictionary of trained models
        """
        configs = self._get_model_configs()

        if models_to_train is None:
            models_to_train = list(configs.keys())

        results = {}
        for model_name in models_to_train:
            try:
                print(f"Training {model_name}...")
                trained = self.train_single_model(
                    model_name,
                    tune_hyperparameters=tune_hyperparameters
                )
                results[model_name] = trained
                print(f"  Train R²: {trained.train_score:.4f}")
                print(f"  Val R²:   {trained.val_score:.4f}")
                print(f"  Test R²:  {trained.test_score:.4f}")
                print(f"  CV Mean:  {np.mean(trained.cv_scores):.4f} ± {np.std(trained.cv_scores):.4f}")
                print(f"  Time:     {trained.training_time:.2f}s")
                print()
            except Exception as e:
                print(f"Error training {model_name}: {e}")

        return results

    def get_best_model(self, metric: str = 'val_score') -> Optional[TrainedModel]:
        """
        Get the best performing model based on specified metric.

        Args:
            metric: Metric to use ('val_score', 'test_score', 'cv_mean')

        Returns:
            Best TrainedModel or None if no models trained
        """
        if not self.models:
            return None

        def get_score(m: TrainedModel) -> float:
            if metric == 'val_score':
                return m.val_score
            elif metric == 'test_score':
                return m.test_score
            elif metric == 'cv_mean':
                return np.mean(m.cv_scores)
            else:
                return m.val_score

        return max(self.models.values(), key=get_score)

    def get_model_comparison(self) -> pd.DataFrame:
        """
        Get a comparison DataFrame of all trained models.

        Returns:
            DataFrame with model performance metrics
        """
        if not self.models:
            return pd.DataFrame()

        rows = []
        for name, model in self.models.items():
            rows.append({
                'Model': name,
                'Train R²': model.train_score,
                'Val R²': model.val_score,
                'Test R²': model.test_score,
                'CV Mean': np.mean(model.cv_scores),
                'CV Std': np.std(model.cv_scores),
                'Training Time (s)': model.training_time,
                'Best Params': str(model.best_params) if model.best_params else 'N/A'
            })

        df = pd.DataFrame(rows)
        df = df.sort_values('Val R²', ascending=False).reset_index(drop=True)
        return df

    def predict(
        self,
        X: pd.DataFrame,
        model_name: Optional[str] = None
    ) -> np.ndarray:
        """
        Make predictions using a trained model.

        Args:
            X: Feature matrix
            model_name: Model to use (None = best model)

        Returns:
            Array of predictions
        """
        if model_name is None:
            trained = self.get_best_model()
            if trained is None:
                raise ValueError("No models trained yet.")
        else:
            if model_name not in self.models:
                raise ValueError(f"Model {model_name} not found.")
            trained = self.models[model_name]

        # Ensure same features
        X_aligned = X[trained.feature_names]

        # Scale if scaler was used
        if hasattr(self, 'scaler') and self.scaler is not None:
            X_scaled = self.scaler.transform(X_aligned)
        else:
            X_scaled = X_aligned.values

        return trained.model.predict(X_scaled)

    def get_feature_importance(
        self,
        model_name: Optional[str] = None,
        top_n: int = 20
    ) -> pd.DataFrame:
        """
        Get feature importance from a trained model.

        Args:
            model_name: Model to use (None = best model)
            top_n: Number of top features to return

        Returns:
            DataFrame with feature importance
        """
        if model_name is None:
            trained = self.get_best_model()
        else:
            trained = self.models.get(model_name)

        if trained is None:
            raise ValueError("No model found.")

        model = trained.model

        # Get feature importance based on model type
        if hasattr(model, 'feature_importances_'):
            # Tree-based models
            importance = model.feature_importances_
        elif hasattr(model, 'coef_'):
            # Linear models
            importance = np.abs(model.coef_)
        else:
            raise ValueError(f"Model {trained.name} doesn't support feature importance.")

        df = pd.DataFrame({
            'Feature': trained.feature_names,
            'Importance': importance
        })
        df = df.sort_values('Importance', ascending=False).head(top_n)
        df['Importance_Pct'] = df['Importance'] / df['Importance'].sum() * 100

        return df.reset_index(drop=True)

    def save_model(
        self,
        model_name: str,
        filepath: Union[str, Path]
    ) -> None:
        """
        Save a trained model to disk.

        Args:
            model_name: Name of model to save
            filepath: Path to save file
        """
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not found.")

        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        # Save model and metadata
        save_data = {
            'model': self.models[model_name],
            'scaler': self.scaler,
            'config': self.config
        }

        with open(filepath, 'wb') as f:
            pickle.dump(save_data, f)

    def load_model(
        self,
        filepath: Union[str, Path]
    ) -> TrainedModel:
        """
        Load a trained model from disk.

        Args:
            filepath: Path to saved model

        Returns:
            Loaded TrainedModel
        """
        with open(filepath, 'rb') as f:
            save_data = pickle.load(f)

        trained_model = save_data['model']
        self.scaler = save_data['scaler']
        self.config = save_data['config']
        self.models[trained_model.name] = trained_model
        self.feature_names = trained_model.feature_names

        return trained_model

    def save_all_models(self, directory: Union[str, Path]) -> List[str]:
        """
        Save all trained models to a directory.

        Args:
            directory: Directory to save models

        Returns:
            List of saved file paths
        """
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)

        saved_files = []
        for model_name in self.models:
            filepath = directory / f"{model_name}_model.pkl"
            self.save_model(model_name, filepath)
            saved_files.append(str(filepath))

        # Save comparison report
        comparison = self.get_model_comparison()
        comparison.to_csv(directory / "model_comparison.csv", index=False)

        return saved_files


def quick_train(
    X: pd.DataFrame,
    y: pd.Series,
    models: Optional[List[str]] = None,
    tune: bool = False
) -> Tuple[ModelTrainer, TrainedModel]:
    """
    Quick utility function to train models with minimal setup.

    Args:
        X: Feature matrix
        y: Target variable
        models: Models to train (None = ['random_forest', 'gradient_boosting'])
        tune: Whether to tune hyperparameters

    Returns:
        Tuple of (trainer, best_model)
    """
    if models is None:
        models = ['linear_regression', 'random_forest', 'gradient_boosting']
        if XGBOOST_AVAILABLE:
            models.append('xgboost')

    trainer = ModelTrainer()
    split_info = trainer.prepare_data(X, y)
    print(f"Data split: {split_info['train_size']} train / "
          f"{split_info['val_size']} val / {split_info['test_size']} test")
    print(f"Features: {split_info['n_features']}")
    print()

    trainer.train_all_models(tune_hyperparameters=tune, models_to_train=models)

    best = trainer.get_best_model()
    print(f"\nBest model: {best.name} (Val R² = {best.val_score:.4f})")

    return trainer, best
