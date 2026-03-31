"""
Model Evaluation Module for Inventory Optimization ML Pipeline

This module handles:
- Comprehensive model evaluation metrics (RMSE, MAE, R², MAPE)
- Prediction vs Actual analysis
- Residual analysis
- Feature importance visualization data
- Model performance reports
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    mean_absolute_percentage_error,
    explained_variance_score
)
from scipy import stats
import json
from datetime import datetime


@dataclass
class EvaluationMetrics:
    """Container for evaluation metrics"""
    rmse: float
    mae: float
    r2: float
    mape: float
    explained_variance: float
    n_samples: int

    def to_dict(self) -> Dict:
        return {
            'RMSE': self.rmse,
            'MAE': self.mae,
            'R²': self.r2,
            'MAPE (%)': self.mape * 100,
            'Explained Variance': self.explained_variance,
            'N Samples': self.n_samples
        }


@dataclass
class ResidualAnalysis:
    """Container for residual analysis results"""
    mean_residual: float
    std_residual: float
    skewness: float
    kurtosis: float
    normality_pvalue: float
    is_normally_distributed: bool
    heteroscedasticity_present: bool
    outlier_count: int
    outlier_indices: List[int]


@dataclass
class EvaluationReport:
    """Complete evaluation report for a model"""
    model_name: str
    timestamp: str
    train_metrics: EvaluationMetrics
    val_metrics: EvaluationMetrics
    test_metrics: EvaluationMetrics
    residual_analysis: ResidualAnalysis
    feature_importance: Optional[pd.DataFrame]
    predictions_sample: pd.DataFrame

    def summary(self) -> str:
        """Generate text summary of evaluation"""
        lines = [
            f"=" * 60,
            f"Model Evaluation Report: {self.model_name}",
            f"Generated: {self.timestamp}",
            f"=" * 60,
            "",
            "Performance Metrics:",
            f"  {'Metric':<20} {'Train':>12} {'Val':>12} {'Test':>12}",
            f"  {'-' * 56}",
            f"  {'RMSE':<20} {self.train_metrics.rmse:>12.4f} {self.val_metrics.rmse:>12.4f} {self.test_metrics.rmse:>12.4f}",
            f"  {'MAE':<20} {self.train_metrics.mae:>12.4f} {self.val_metrics.mae:>12.4f} {self.test_metrics.mae:>12.4f}",
            f"  {'R²':<20} {self.train_metrics.r2:>12.4f} {self.val_metrics.r2:>12.4f} {self.test_metrics.r2:>12.4f}",
            f"  {'MAPE (%)':<20} {self.train_metrics.mape*100:>12.2f} {self.val_metrics.mape*100:>12.2f} {self.test_metrics.mape*100:>12.2f}",
            "",
            "Residual Analysis (Test Set):",
            f"  Mean Residual:     {self.residual_analysis.mean_residual:.4f}",
            f"  Std Residual:      {self.residual_analysis.std_residual:.4f}",
            f"  Skewness:          {self.residual_analysis.skewness:.4f}",
            f"  Kurtosis:          {self.residual_analysis.kurtosis:.4f}",
            f"  Normal (p>0.05):   {self.residual_analysis.is_normally_distributed}",
            f"  Outliers:          {self.residual_analysis.outlier_count}",
            "",
            "Model Assessment:",
        ]

        # Add assessment based on metrics
        if self.test_metrics.r2 >= 0.9:
            lines.append("  ✓ Excellent fit (R² >= 0.9)")
        elif self.test_metrics.r2 >= 0.7:
            lines.append("  ✓ Good fit (R² >= 0.7)")
        elif self.test_metrics.r2 >= 0.5:
            lines.append("  ~ Moderate fit (R² >= 0.5)")
        else:
            lines.append("  ✗ Poor fit (R² < 0.5)")

        # Check for overfitting
        overfit_gap = self.train_metrics.r2 - self.test_metrics.r2
        if overfit_gap > 0.1:
            lines.append(f"  ⚠ Possible overfitting (train-test gap: {overfit_gap:.3f})")
        else:
            lines.append("  ✓ No significant overfitting detected")

        lines.append("=" * 60)
        return "\n".join(lines)


class ModelEvaluator:
    """
    Comprehensive model evaluation for demand forecasting models.

    Provides:
    - Multiple evaluation metrics
    - Residual analysis
    - Prediction vs Actual comparisons
    - Feature importance analysis
    - Visual data for plotting
    """

    def __init__(self):
        self.reports: Dict[str, EvaluationReport] = {}

    def calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray
    ) -> EvaluationMetrics:
        """
        Calculate comprehensive evaluation metrics.

        Args:
            y_true: Actual values
            y_pred: Predicted values

        Returns:
            EvaluationMetrics object
        """
        # Handle edge cases for MAPE
        mask = y_true != 0
        if mask.sum() > 0:
            mape = mean_absolute_percentage_error(y_true[mask], y_pred[mask])
        else:
            mape = np.nan

        return EvaluationMetrics(
            rmse=np.sqrt(mean_squared_error(y_true, y_pred)),
            mae=mean_absolute_error(y_true, y_pred),
            r2=r2_score(y_true, y_pred),
            mape=mape,
            explained_variance=explained_variance_score(y_true, y_pred),
            n_samples=len(y_true)
        )

    def analyze_residuals(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        outlier_threshold: float = 3.0
    ) -> ResidualAnalysis:
        """
        Perform residual analysis for model diagnostics.

        Args:
            y_true: Actual values
            y_pred: Predicted values
            outlier_threshold: Z-score threshold for outliers

        Returns:
            ResidualAnalysis object
        """
        residuals = y_true - y_pred

        # Basic statistics
        mean_residual = np.mean(residuals)
        std_residual = np.std(residuals)

        # Distribution characteristics
        skewness = stats.skew(residuals)
        kurtosis = stats.kurtosis(residuals)

        # Normality test (Shapiro-Wilk for small samples, else D'Agostino-Pearson)
        if len(residuals) < 5000:
            _, normality_pvalue = stats.shapiro(residuals[:5000])  # Shapiro has sample limit
        else:
            _, normality_pvalue = stats.normaltest(residuals)

        # Heteroscedasticity check (Breusch-Pagan approximation)
        # Simple check: correlation between abs(residuals) and predictions
        correlation = np.corrcoef(np.abs(residuals), y_pred)[0, 1]
        heteroscedasticity_present = abs(correlation) > 0.3

        # Outlier detection
        z_scores = np.abs((residuals - mean_residual) / std_residual)
        outlier_indices = np.where(z_scores > outlier_threshold)[0].tolist()

        return ResidualAnalysis(
            mean_residual=mean_residual,
            std_residual=std_residual,
            skewness=skewness,
            kurtosis=kurtosis,
            normality_pvalue=normality_pvalue,
            is_normally_distributed=normality_pvalue > 0.05,
            heteroscedasticity_present=heteroscedasticity_present,
            outlier_count=len(outlier_indices),
            outlier_indices=outlier_indices
        )

    def evaluate_model(
        self,
        trainer,  # ModelTrainer instance
        model_name: Optional[str] = None
    ) -> EvaluationReport:
        """
        Generate comprehensive evaluation report for a trained model.

        Args:
            trainer: ModelTrainer instance with trained models
            model_name: Name of model to evaluate (None = best model)

        Returns:
            EvaluationReport object
        """
        if model_name is None:
            trained = trainer.get_best_model()
            model_name = trained.name
        else:
            trained = trainer.models.get(model_name)

        if trained is None:
            raise ValueError(f"Model {model_name} not found.")

        # Get predictions for each split
        y_train_pred = trained.model.predict(trainer.X_train)
        y_val_pred = trained.model.predict(trainer.X_val)
        y_test_pred = trained.model.predict(trainer.X_test)

        # Calculate metrics for each split
        train_metrics = self.calculate_metrics(
            trainer.y_train.values, y_train_pred
        )
        val_metrics = self.calculate_metrics(
            trainer.y_val.values, y_val_pred
        )
        test_metrics = self.calculate_metrics(
            trainer.y_test.values, y_test_pred
        )

        # Residual analysis on test set
        residual_analysis = self.analyze_residuals(
            trainer.y_test.values, y_test_pred
        )

        # Feature importance (if available)
        try:
            feature_importance = trainer.get_feature_importance(model_name)
        except (ValueError, AttributeError):
            feature_importance = None

        # Sample predictions for visualization
        sample_size = min(100, len(trainer.y_test))
        predictions_sample = pd.DataFrame({
            'Actual': trainer.y_test.values[:sample_size],
            'Predicted': y_test_pred[:sample_size],
            'Residual': trainer.y_test.values[:sample_size] - y_test_pred[:sample_size],
            'Percent_Error': ((y_test_pred[:sample_size] - trainer.y_test.values[:sample_size])
                             / np.maximum(trainer.y_test.values[:sample_size], 1) * 100)
        })

        report = EvaluationReport(
            model_name=model_name,
            timestamp=datetime.now().isoformat(),
            train_metrics=train_metrics,
            val_metrics=val_metrics,
            test_metrics=test_metrics,
            residual_analysis=residual_analysis,
            feature_importance=feature_importance,
            predictions_sample=predictions_sample
        )

        self.reports[model_name] = report
        return report

    def evaluate_all_models(self, trainer) -> Dict[str, EvaluationReport]:
        """
        Evaluate all trained models.

        Args:
            trainer: ModelTrainer instance

        Returns:
            Dictionary of evaluation reports
        """
        reports = {}
        for model_name in trainer.models:
            reports[model_name] = self.evaluate_model(trainer, model_name)
        return reports

    def get_comparison_table(self) -> pd.DataFrame:
        """
        Get comparison table of all evaluated models.

        Returns:
            DataFrame with metrics comparison
        """
        if not self.reports:
            return pd.DataFrame()

        rows = []
        for name, report in self.reports.items():
            rows.append({
                'Model': name,
                'Train RMSE': report.train_metrics.rmse,
                'Val RMSE': report.val_metrics.rmse,
                'Test RMSE': report.test_metrics.rmse,
                'Train R²': report.train_metrics.r2,
                'Val R²': report.val_metrics.r2,
                'Test R²': report.test_metrics.r2,
                'Test MAE': report.test_metrics.mae,
                'Test MAPE (%)': report.test_metrics.mape * 100,
                'Outliers': report.residual_analysis.outlier_count,
                'Overfit Risk': report.train_metrics.r2 - report.test_metrics.r2 > 0.1
            })

        df = pd.DataFrame(rows)
        return df.sort_values('Val R²', ascending=False).reset_index(drop=True)

    def get_prediction_vs_actual_data(
        self,
        trainer,
        model_name: Optional[str] = None,
        split: str = 'test'
    ) -> pd.DataFrame:
        """
        Get data for prediction vs actual plots.

        Args:
            trainer: ModelTrainer instance
            model_name: Model to use
            split: 'train', 'val', or 'test'

        Returns:
            DataFrame with actual and predicted values
        """
        if model_name is None:
            trained = trainer.get_best_model()
        else:
            trained = trainer.models.get(model_name)

        if trained is None:
            raise ValueError("No model found.")

        # Select appropriate split
        if split == 'train':
            X, y = trainer.X_train, trainer.y_train
        elif split == 'val':
            X, y = trainer.X_val, trainer.y_val
        else:
            X, y = trainer.X_test, trainer.y_test

        y_pred = trained.model.predict(X)

        return pd.DataFrame({
            'Actual': y.values,
            'Predicted': y_pred,
            'Residual': y.values - y_pred,
            'Index': range(len(y))
        })

    def get_residual_plot_data(
        self,
        trainer,
        model_name: Optional[str] = None
    ) -> Dict[str, pd.DataFrame]:
        """
        Get data for residual diagnostic plots.

        Args:
            trainer: ModelTrainer instance
            model_name: Model to use

        Returns:
            Dictionary with DataFrames for various residual plots
        """
        if model_name is None:
            trained = trainer.get_best_model()
        else:
            trained = trainer.models.get(model_name)

        y_pred = trained.model.predict(trainer.X_test)
        residuals = trainer.y_test.values - y_pred

        # Standardized residuals
        std_residuals = (residuals - np.mean(residuals)) / np.std(residuals)

        # Q-Q plot data
        sorted_residuals = np.sort(std_residuals)
        n = len(sorted_residuals)
        theoretical_quantiles = stats.norm.ppf(np.arange(1, n + 1) / (n + 1))

        return {
            'residuals_vs_fitted': pd.DataFrame({
                'Fitted': y_pred,
                'Residuals': residuals,
                'Std_Residuals': std_residuals
            }),
            'residual_histogram': pd.DataFrame({
                'Residuals': residuals
            }),
            'qq_plot': pd.DataFrame({
                'Theoretical': theoretical_quantiles,
                'Sample': sorted_residuals
            }),
            'residuals_vs_index': pd.DataFrame({
                'Index': range(len(residuals)),
                'Residuals': residuals
            })
        }

    def get_learning_curve_data(
        self,
        trainer,
        model_name: str,
        train_sizes: Optional[List[float]] = None
    ) -> pd.DataFrame:
        """
        Generate learning curve data showing performance vs training size.

        Args:
            trainer: ModelTrainer instance
            model_name: Model to evaluate
            train_sizes: List of training set proportions to use

        Returns:
            DataFrame with learning curve data
        """
        from sklearn.model_selection import learning_curve

        if train_sizes is None:
            train_sizes = [0.2, 0.4, 0.6, 0.8, 1.0]

        trained = trainer.models.get(model_name)
        if trained is None:
            raise ValueError(f"Model {model_name} not found.")

        # Combine train and val for learning curve analysis
        X_combined = pd.concat([trainer.X_train, trainer.X_val])
        y_combined = pd.concat([trainer.y_train, trainer.y_val])

        train_sizes_abs, train_scores, val_scores = learning_curve(
            trained.model.__class__(**trained.model.get_params()),
            X_combined, y_combined,
            train_sizes=train_sizes,
            cv=5,
            scoring='r2',
            n_jobs=-1
        )

        return pd.DataFrame({
            'Train_Size': train_sizes_abs,
            'Train_Mean': train_scores.mean(axis=1),
            'Train_Std': train_scores.std(axis=1),
            'Val_Mean': val_scores.mean(axis=1),
            'Val_Std': val_scores.std(axis=1)
        })

    def export_report(
        self,
        model_name: str,
        filepath: str,
        format: str = 'json'
    ) -> None:
        """
        Export evaluation report to file.

        Args:
            model_name: Model report to export
            filepath: Output file path
            format: 'json' or 'txt'
        """
        if model_name not in self.reports:
            raise ValueError(f"No report for model {model_name}")

        report = self.reports[model_name]

        if format == 'txt':
            with open(filepath, 'w') as f:
                f.write(report.summary())
        else:
            # JSON export
            export_data = {
                'model_name': report.model_name,
                'timestamp': report.timestamp,
                'metrics': {
                    'train': report.train_metrics.to_dict(),
                    'val': report.val_metrics.to_dict(),
                    'test': report.test_metrics.to_dict()
                },
                'residual_analysis': {
                    'mean': report.residual_analysis.mean_residual,
                    'std': report.residual_analysis.std_residual,
                    'skewness': report.residual_analysis.skewness,
                    'kurtosis': report.residual_analysis.kurtosis,
                    'is_normal': report.residual_analysis.is_normally_distributed,
                    'outlier_count': report.residual_analysis.outlier_count
                }
            }

            with open(filepath, 'w') as f:
                json.dump(export_data, f, indent=2)


def quick_evaluate(trainer, model_name: Optional[str] = None) -> EvaluationReport:
    """
    Quick utility function to evaluate a model.

    Args:
        trainer: ModelTrainer instance
        model_name: Model to evaluate

    Returns:
        EvaluationReport
    """
    evaluator = ModelEvaluator()
    report = evaluator.evaluate_model(trainer, model_name)
    print(report.summary())
    return report
