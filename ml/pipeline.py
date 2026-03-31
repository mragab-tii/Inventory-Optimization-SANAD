"""
ML Pipeline Module for Inventory Optimization

This module provides a complete end-to-end pipeline that integrates:
- Data preprocessing
- Feature engineering
- Model training
- Model evaluation

Usage:
    pipeline = InventoryMLPipeline()
    pipeline.run(csv_path='data.csv', target='total_annual_demand')
    predictions = pipeline.predict(new_data)
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
import json
import pickle

from .data_preprocessing import DataPreprocessor
from .feature_engineering import FeatureEngineer
from .model_training import ModelTrainer, TrainingConfig
from .model_evaluation import ModelEvaluator, EvaluationReport


@dataclass
class PipelineConfig:
    """Configuration for the ML pipeline"""
    # Preprocessing
    remove_duplicates: bool = True
    handle_nulls: bool = True
    remove_outliers: bool = True
    outlier_method: str = 'iqr'
    outlier_threshold: float = 1.5

    # Feature Engineering
    create_demand_features: bool = True
    create_weibull_features: bool = True
    create_interaction_features: bool = True
    create_abc_features: bool = True
    scale_features: bool = True

    # Training
    test_size: float = 0.15
    val_size: float = 0.15
    cv_folds: int = 5
    tune_hyperparameters: bool = True
    models_to_train: Optional[List[str]] = None

    # Columns
    demand_columns: List[str] = field(default_factory=lambda: [
        f'demand_month{i}' for i in range(1, 13)
    ])
    weibull_shape_col: str = 'weibull_shape_beta'
    weibull_scale_col: str = 'weibull_scale_eta_hours'
    criticality_col: str = 'criticality'
    categorical_cols: List[str] = field(default_factory=lambda: [
        'category', 'system'
    ])


@dataclass
class PipelineResult:
    """Result of a pipeline run"""
    success: bool
    best_model_name: str
    best_model_r2: float
    feature_count: int
    sample_count: int
    preprocessing_report: Dict
    evaluation_report: Optional[EvaluationReport]
    model_comparison: pd.DataFrame
    feature_importance: pd.DataFrame
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    errors: List[str] = field(default_factory=list)


class InventoryMLPipeline:
    """
    End-to-end ML pipeline for inventory demand forecasting.

    This pipeline handles the complete workflow from raw CSV data
    to trained models with evaluation metrics.
    """

    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or PipelineConfig()
        self.preprocessor = DataPreprocessor()
        self.feature_engineer = FeatureEngineer()
        self.trainer = ModelTrainer(TrainingConfig(
            test_size=self.config.test_size,
            val_size=self.config.val_size,
            cv_folds=self.config.cv_folds
        ))
        self.evaluator = ModelEvaluator()

        # State
        self.is_fitted = False
        self.feature_names: List[str] = []
        self.target_name: str = ''
        self.raw_data: Optional[pd.DataFrame] = None
        self.processed_data: Optional[pd.DataFrame] = None
        self.features: Optional[pd.DataFrame] = None
        self.target: Optional[pd.Series] = None

    def run(
        self,
        data: Union[str, Path, pd.DataFrame],
        target: str = 'total_annual_demand',
        verbose: bool = True
    ) -> PipelineResult:
        """
        Run the complete ML pipeline.

        Args:
            data: Path to CSV file or DataFrame
            target: Name of target variable
            verbose: Print progress information

        Returns:
            PipelineResult with all results
        """
        errors = []
        self.target_name = target

        if verbose:
            print("=" * 60)
            print("INVENTORY OPTIMIZATION ML PIPELINE")
            print("=" * 60)
            print()

        # ========================================
        # STEP 1: Load and Preprocess Data
        # ========================================
        if verbose:
            print("STEP 1: Data Preprocessing")
            print("-" * 40)

        try:
            # Load data
            if isinstance(data, (str, Path)):
                self.raw_data = self.preprocessor.load_data(str(data))
                if verbose:
                    print(f"  Loaded {len(self.raw_data)} rows from {data}")
            else:
                self.raw_data = data.copy()
                if verbose:
                    print(f"  Using provided DataFrame with {len(self.raw_data)} rows")

            # Initialize processing data
            processed_df = self.raw_data.copy()
            duplicates_removed = 0
            nulls_filled = 0
            outliers_removed = 0

            # Remove duplicates
            if self.config.remove_duplicates:
                processed_df, duplicates_removed = self.preprocessor.remove_duplicates(processed_df)
                if verbose:
                    print(f"  Removed {duplicates_removed} duplicates")

            # Handle NULL values
            if self.config.handle_nulls:
                processed_df, null_info = self.preprocessor.handle_null_values(processed_df)
                nulls_filled = sum(null_info.values())
                if verbose:
                    print(f"  Handled {nulls_filled} NULL values")

            # Fix data types
            processed_df = self.preprocessor.fix_data_types(processed_df)

            # Validate data
            valid, issues, warnings_list = self.preprocessor.validate_data(processed_df)
            if not valid:
                for issue in issues:
                    errors.append(f"Validation: {issue}")
                if verbose:
                    print(f"  ⚠ Validation issues: {len(issues)}")

            # Remove outliers
            if self.config.remove_outliers:
                processed_df, outliers_removed = self.preprocessor.remove_outliers(
                    processed_df,
                    method=self.config.outlier_method,
                    threshold=self.config.outlier_threshold
                )
                if verbose:
                    print(f"  Removed {outliers_removed} outliers")

            self.processed_data = processed_df.copy()
            preprocessing_report = {
                'original_rows': len(self.raw_data),
                'final_rows': len(processed_df),
                'duplicates_removed': duplicates_removed,
                'nulls_filled': nulls_filled,
                'outliers_removed': outliers_removed
            }

            if verbose:
                print(f"  Final dataset: {len(self.processed_data)} rows")
                print()

        except Exception as e:
            errors.append(f"Preprocessing error: {str(e)}")
            return PipelineResult(
                success=False,
                best_model_name='',
                best_model_r2=0.0,
                feature_count=0,
                sample_count=0,
                preprocessing_report={},
                evaluation_report=None,
                model_comparison=pd.DataFrame(),
                feature_importance=pd.DataFrame(),
                errors=errors
            )

        # ========================================
        # STEP 2: Feature Engineering
        # ========================================
        if verbose:
            print("STEP 2: Feature Engineering")
            print("-" * 40)

        try:
            features_df = self.processed_data.copy()

            # Create demand features
            if self.config.create_demand_features:
                features_df = self.feature_engineer.create_demand_features(
                    features_df,
                    self.config.demand_columns
                )
                if verbose:
                    print("  Created demand features (mean, std, trend, etc.)")

            # Create Weibull features
            if self.config.create_weibull_features:
                # Check if columns exist
                has_weibull = (
                    self.config.weibull_shape_col in features_df.columns and
                    self.config.weibull_scale_col in features_df.columns
                )
                if has_weibull:
                    features_df = self.feature_engineer.create_weibull_features(
                        features_df,
                        self.config.weibull_shape_col,
                        self.config.weibull_scale_col
                    )
                    if verbose:
                        print("  Created Weibull features (failure probability, reliability)")
                else:
                    if verbose:
                        print("  Skipped Weibull features (columns not found)")

            # Encode criticality
            if self.config.criticality_col in features_df.columns:
                features_df = self.feature_engineer.encode_criticality(
                    features_df,
                    self.config.criticality_col
                )
                if verbose:
                    print("  Encoded criticality")

            # Encode categorical columns
            for col in self.config.categorical_cols:
                if col in features_df.columns:
                    features_df = self.feature_engineer.encode_categorical(
                        features_df, col
                    )
            if verbose:
                print(f"  Encoded {len(self.config.categorical_cols)} categorical columns")

            # Create interaction features
            if self.config.create_interaction_features:
                features_df = self.feature_engineer.create_interaction_features(
                    features_df
                )
                if verbose:
                    print("  Created interaction features")

            # Create ABC features
            if self.config.create_abc_features and target in features_df.columns:
                features_df = self.feature_engineer.create_abc_features(
                    features_df,
                    value_col=target
                )
                if verbose:
                    print("  Created ABC classification features")

            # Select feature columns (numeric only, exclude target and identifiers)
            # IMPORTANT: Also exclude demand-derived features that would leak the target
            # when predicting total_annual_demand (since demand_mean * 12 = total_annual_demand)
            leaky_features = []
            if target == 'total_annual_demand':
                # These features are direct transformations of the target - data leakage!
                leaky_features = [
                    'demand_mean', 'demand_std', 'demand_cv', 'demand_min', 'demand_max',
                    'demand_range', 'demand_trend', 'demand_last_3_avg', 'demand_first_3_avg',
                    'demand_growth', 'has_zero_demand', 'zero_demand_months', 'peak_month',
                    'demand_seasonality', 'annual_value', 'value_rank'
                ]

            exclude_cols = [
                target, 'component_id', 'component_name',
                self.config.criticality_col
            ] + self.config.demand_columns + self.config.categorical_cols + leaky_features

            feature_cols = [
                col for col in features_df.columns
                if col not in exclude_cols
                and features_df[col].dtype in ['int64', 'float64']
            ]

            self.features = features_df[feature_cols].copy()
            self.target = features_df[target].copy()
            self.feature_names = feature_cols

            # Scale features if requested
            if self.config.scale_features:
                self.features = self.feature_engineer.scale_numerical_features(
                    self.features
                )

            if verbose:
                print(f"  Total features: {len(feature_cols)}")
                if leaky_features:
                    print(f"  (Excluded {len(leaky_features)} leaky demand features to prevent data leakage)")
                print(f"  Features used: {feature_cols[:10]}{'...' if len(feature_cols) > 10 else ''}")
                print()

        except Exception as e:
            errors.append(f"Feature engineering error: {str(e)}")
            import traceback
            traceback.print_exc()
            return PipelineResult(
                success=False,
                best_model_name='',
                best_model_r2=0.0,
                feature_count=0,
                sample_count=len(self.processed_data) if self.processed_data is not None else 0,
                preprocessing_report=preprocessing_report,
                evaluation_report=None,
                model_comparison=pd.DataFrame(),
                feature_importance=pd.DataFrame(),
                errors=errors
            )

        # ========================================
        # STEP 3: Model Training
        # ========================================
        if verbose:
            print("STEP 3: Model Training")
            print("-" * 40)

        try:
            # Prepare data splits
            split_info = self.trainer.prepare_data(
                self.features,
                self.target,
                scale_features=False  # Already scaled
            )

            if verbose:
                print(f"  Train: {split_info['train_size']} ({split_info['train_pct']:.1f}%)")
                print(f"  Val:   {split_info['val_size']} ({split_info['val_pct']:.1f}%)")
                print(f"  Test:  {split_info['test_size']} ({split_info['test_pct']:.1f}%)")
                print()

            # Train models
            models_to_train = self.config.models_to_train or [
                'linear_regression',
                'ridge',
                'random_forest',
                'gradient_boosting'
            ]

            self.trainer.train_all_models(
                tune_hyperparameters=self.config.tune_hyperparameters,
                models_to_train=models_to_train
            )

            self.is_fitted = True

        except Exception as e:
            errors.append(f"Training error: {str(e)}")
            import traceback
            traceback.print_exc()
            return PipelineResult(
                success=False,
                best_model_name='',
                best_model_r2=0.0,
                feature_count=len(self.feature_names),
                sample_count=len(self.processed_data),
                preprocessing_report=preprocessing_report,
                evaluation_report=None,
                model_comparison=pd.DataFrame(),
                feature_importance=pd.DataFrame(),
                errors=errors
            )

        # ========================================
        # STEP 4: Model Evaluation
        # ========================================
        if verbose:
            print("STEP 4: Model Evaluation")
            print("-" * 40)

        try:
            # Evaluate all models
            self.evaluator.evaluate_all_models(self.trainer)

            # Get best model
            best_model = self.trainer.get_best_model()
            best_report = self.evaluator.reports.get(best_model.name)

            # Get comparison and feature importance
            model_comparison = self.evaluator.get_comparison_table()
            try:
                feature_importance = self.trainer.get_feature_importance(
                    best_model.name, top_n=20
                )
            except ValueError:
                feature_importance = pd.DataFrame()

            if verbose:
                print(f"\n  Best Model: {best_model.name}")
                print(f"  Test R²: {best_model.test_score:.4f}")
                print()

                if best_report:
                    print(best_report.summary())

        except Exception as e:
            errors.append(f"Evaluation error: {str(e)}")
            best_model = self.trainer.get_best_model()
            best_report = None
            model_comparison = self.trainer.get_model_comparison()
            feature_importance = pd.DataFrame()

        # ========================================
        # Return Results
        # ========================================
        return PipelineResult(
            success=len(errors) == 0,
            best_model_name=best_model.name if best_model else '',
            best_model_r2=best_model.test_score if best_model else 0.0,
            feature_count=len(self.feature_names),
            sample_count=len(self.processed_data),
            preprocessing_report=preprocessing_report,
            evaluation_report=best_report,
            model_comparison=model_comparison,
            feature_importance=feature_importance,
            errors=errors
        )

    def predict(
        self,
        data: pd.DataFrame,
        model_name: Optional[str] = None
    ) -> np.ndarray:
        """
        Make predictions on new data.

        Args:
            data: New data (raw format, same as training data)
            model_name: Model to use (None = best model)

        Returns:
            Array of predictions
        """
        if not self.is_fitted:
            raise ValueError("Pipeline not fitted. Call run() first.")

        # Apply same feature engineering
        features_df = data.copy()

        if self.config.create_demand_features:
            features_df = self.feature_engineer.create_demand_features(
                features_df,
                self.config.demand_columns
            )

        if self.config.create_weibull_features:
            has_weibull = (
                self.config.weibull_shape_col in features_df.columns and
                self.config.weibull_scale_col in features_df.columns
            )
            if has_weibull:
                features_df = self.feature_engineer.create_weibull_features(
                    features_df,
                    self.config.weibull_shape_col,
                    self.config.weibull_scale_col
                )

        if self.config.criticality_col in features_df.columns:
            features_df = self.feature_engineer.encode_criticality(
                features_df,
                self.config.criticality_col
            )

        for col in self.config.categorical_cols:
            if col in features_df.columns:
                features_df = self.feature_engineer.encode_categorical(
                    features_df, col
                )

        if self.config.create_interaction_features:
            features_df = self.feature_engineer.create_interaction_features(
                features_df
            )

        # Select only the features used in training
        X = features_df[self.feature_names]

        # Make predictions
        return self.trainer.predict(X, model_name)

    def save(self, directory: Union[str, Path]) -> List[str]:
        """
        Save the complete pipeline to disk.

        Args:
            directory: Directory to save pipeline

        Returns:
            List of saved file paths
        """
        if not self.is_fitted:
            raise ValueError("Pipeline not fitted. Call run() first.")

        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)

        saved_files = []

        # Save configuration
        config_path = directory / 'pipeline_config.json'
        with open(config_path, 'w') as f:
            json.dump({
                'feature_names': self.feature_names,
                'target_name': self.target_name,
                'config': {
                    k: v for k, v in self.config.__dict__.items()
                    if not k.startswith('_')
                }
            }, f, indent=2, default=str)
        saved_files.append(str(config_path))

        # Save models
        model_files = self.trainer.save_all_models(directory / 'models')
        saved_files.extend(model_files)

        # Save feature engineer state (scalers, encoders)
        fe_path = directory / 'feature_engineer.pkl'
        with open(fe_path, 'wb') as f:
            pickle.dump(self.feature_engineer, f)
        saved_files.append(str(fe_path))

        return saved_files

    def load(self, directory: Union[str, Path]) -> None:
        """
        Load a saved pipeline from disk.

        Args:
            directory: Directory containing saved pipeline
        """
        directory = Path(directory)

        # Load configuration
        with open(directory / 'pipeline_config.json', 'r') as f:
            config_data = json.load(f)
            self.feature_names = config_data['feature_names']
            self.target_name = config_data['target_name']

        # Load feature engineer
        with open(directory / 'feature_engineer.pkl', 'rb') as f:
            self.feature_engineer = pickle.load(f)

        # Load models
        models_dir = directory / 'models'
        for model_file in models_dir.glob('*_model.pkl'):
            self.trainer.load_model(model_file)

        self.is_fitted = True

    def get_feature_importance_chart_data(self, top_n: int = 15) -> Dict:
        """
        Get feature importance data formatted for charting.

        Returns:
            Dictionary with chart data
        """
        if not self.is_fitted:
            raise ValueError("Pipeline not fitted.")

        best_model = self.trainer.get_best_model()
        try:
            importance = self.trainer.get_feature_importance(
                best_model.name, top_n=top_n
            )
            return {
                'features': importance['Feature'].tolist(),
                'importance': importance['Importance'].tolist(),
                'importance_pct': importance['Importance_Pct'].tolist(),
                'model': best_model.name
            }
        except ValueError:
            return {'features': [], 'importance': [], 'importance_pct': [], 'model': ''}

    def get_predictions_chart_data(self) -> Dict:
        """
        Get prediction vs actual data for charting.

        Returns:
            Dictionary with chart data
        """
        if not self.is_fitted:
            raise ValueError("Pipeline not fitted.")

        data = self.evaluator.get_prediction_vs_actual_data(self.trainer)
        return {
            'actual': data['Actual'].tolist(),
            'predicted': data['Predicted'].tolist(),
            'residuals': data['Residual'].tolist()
        }


def run_pipeline(
    data_path: str,
    target: str = 'total_annual_demand',
    save_to: Optional[str] = None
) -> PipelineResult:
    """
    Convenience function to run the complete pipeline.

    Args:
        data_path: Path to CSV file
        target: Target variable name
        save_to: Optional directory to save pipeline

    Returns:
        PipelineResult
    """
    pipeline = InventoryMLPipeline()
    result = pipeline.run(data_path, target=target, verbose=True)

    if save_to and result.success:
        pipeline.save(save_to)
        print(f"\nPipeline saved to {save_to}")

    return result
