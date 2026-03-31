"""
Demand Forecasting Module

Provides time-series based demand forecasting using:
- Historical demand patterns
- Seasonality detection
- Trend analysis
- Component characteristics

Supports multiple forecasting methods:
- Moving Average
- Exponential Smoothing
- Random Forest with time features
- Gradient Boosting with time features
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import warnings

warnings.filterwarnings('ignore')


@dataclass
class ForecastResult:
    """Result of demand forecasting for a component"""
    component_id: str
    historical_demand: List[float]
    forecasted_demand: List[float]
    forecast_dates: List[str]
    confidence_lower: List[float]
    confidence_upper: List[float]
    model_used: str
    metrics: Dict[str, float]
    seasonality_detected: bool
    trend_direction: str  # 'increasing', 'decreasing', 'stable'
    forecast_horizon: int


@dataclass
class ForecastSummary:
    """Summary of all forecasts"""
    total_components: int
    total_forecasted_demand: float
    avg_forecast_accuracy: float
    components_with_increasing_trend: int
    components_with_decreasing_trend: int
    high_demand_alerts: List[str]  # Components with unusually high forecasted demand
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class DemandForecaster:
    """
    Time-series demand forecasting for inventory components.

    Uses historical demand data to predict future demand,
    accounting for seasonality, trends, and component characteristics.
    """

    def __init__(self, forecast_horizon: int = 6):
        """
        Initialize forecaster.

        Args:
            forecast_horizon: Number of months to forecast
        """
        self.forecast_horizon = forecast_horizon
        self.models: Dict[str, object] = {}
        self.scalers: Dict[str, StandardScaler] = {}
        self.forecasts: Dict[str, ForecastResult] = {}
        self.is_fitted = False

    def prepare_time_features(self, dates: pd.Series) -> pd.DataFrame:
        """
        Create time-based features for ML models.

        Args:
            dates: Series of dates

        Returns:
            DataFrame with time features
        """
        df = pd.DataFrame()

        # Convert to datetime if needed
        if not pd.api.types.is_datetime64_any_dtype(dates):
            dates = pd.to_datetime(dates)

        # Time features
        df['month'] = dates.dt.month
        df['year'] = dates.dt.year
        df['quarter'] = dates.dt.quarter

        # Cyclical encoding for month (captures seasonality)
        df['month_sin'] = np.sin(2 * np.pi * dates.dt.month / 12)
        df['month_cos'] = np.cos(2 * np.pi * dates.dt.month / 12)

        # Time index (for trend)
        df['time_index'] = np.arange(len(dates))

        # Seasonal indicators
        df['is_summer'] = dates.dt.month.isin([6, 7, 8]).astype(int)
        df['is_winter'] = dates.dt.month.isin([12, 1, 2]).astype(int)

        return df

    def detect_seasonality(self, demand: np.ndarray) -> Tuple[bool, Dict[int, float]]:
        """
        Detect seasonal patterns in demand.

        Args:
            demand: Array of monthly demand values

        Returns:
            Tuple of (has_seasonality, monthly_factors)
        """
        if len(demand) < 12:
            return False, {}

        # Calculate average demand by month
        n_years = len(demand) // 12
        monthly_avgs = {}

        for month in range(12):
            month_values = [demand[i] for i in range(month, len(demand), 12)]
            monthly_avgs[month + 1] = np.mean(month_values)

        overall_avg = np.mean(demand)

        # Calculate seasonal factors
        seasonal_factors = {m: (avg / overall_avg if overall_avg > 0 else 1.0)
                          for m, avg in monthly_avgs.items()}

        # Detect if seasonality is significant
        factor_std = np.std(list(seasonal_factors.values()))
        has_seasonality = factor_std > 0.1  # More than 10% variation

        return has_seasonality, seasonal_factors

    def detect_trend(self, demand: np.ndarray) -> Tuple[str, float]:
        """
        Detect trend in demand.

        Args:
            demand: Array of demand values

        Returns:
            Tuple of (direction, slope)
        """
        if len(demand) < 3:
            return 'stable', 0.0

        x = np.arange(len(demand))

        # Simple linear regression
        n = len(x)
        x_mean = x.mean()
        y_mean = demand.mean()

        numerator = np.sum((x - x_mean) * (demand - y_mean))
        denominator = np.sum((x - x_mean) ** 2)

        slope = numerator / denominator if denominator != 0 else 0

        # Normalize slope by mean demand
        normalized_slope = slope / y_mean if y_mean > 0 else 0

        # Classify trend
        if normalized_slope > 0.01:  # More than 1% increase per period
            direction = 'increasing'
        elif normalized_slope < -0.01:
            direction = 'decreasing'
        else:
            direction = 'stable'

        return direction, slope

    def moving_average_forecast(
        self,
        demand: np.ndarray,
        window: int = 3
    ) -> np.ndarray:
        """
        Simple moving average forecast.

        Args:
            demand: Historical demand
            window: Window size for MA

        Returns:
            Forecasted values
        """
        if len(demand) < window:
            window = len(demand)

        last_avg = np.mean(demand[-window:])
        return np.full(self.forecast_horizon, last_avg)

    def exponential_smoothing_forecast(
        self,
        demand: np.ndarray,
        alpha: float = 0.3
    ) -> np.ndarray:
        """
        Simple exponential smoothing forecast.

        Args:
            demand: Historical demand
            alpha: Smoothing parameter

        Returns:
            Forecasted values
        """
        # Calculate smoothed value
        smoothed = demand[0]
        for val in demand[1:]:
            smoothed = alpha * val + (1 - alpha) * smoothed

        return np.full(self.forecast_horizon, smoothed)

    def ml_forecast(
        self,
        component_id: str,
        demand_history: pd.DataFrame,
        component_features: Optional[pd.Series] = None,
        model_type: str = 'random_forest'
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        ML-based forecast using time features.

        Args:
            component_id: Component identifier
            demand_history: DataFrame with year_month and demand_quantity
            component_features: Optional component characteristics
            model_type: 'random_forest' or 'gradient_boosting'

        Returns:
            Tuple of (forecast, lower_bound, upper_bound)
        """
        # Prepare historical data
        hist = demand_history.copy()
        hist['date'] = pd.to_datetime(hist['year_month'] + '-01')
        hist = hist.sort_values('date')

        # Create time features
        time_features = self.prepare_time_features(hist['date'])

        # Add lag features
        demand_values = hist['demand_quantity'].values
        time_features['lag_1'] = np.roll(demand_values, 1)
        time_features['lag_2'] = np.roll(demand_values, 2)
        time_features['lag_3'] = np.roll(demand_values, 3)
        time_features['rolling_mean_3'] = pd.Series(demand_values).rolling(3, min_periods=1).mean().values
        time_features['rolling_mean_6'] = pd.Series(demand_values).rolling(6, min_periods=1).mean().values

        # Remove first few rows with invalid lags
        start_idx = 3
        X = time_features.iloc[start_idx:].values
        y = demand_values[start_idx:]

        # Train/test split (use last 6 months for validation)
        split_idx = max(len(X) - 6, int(len(X) * 0.8))
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]

        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        # Train model
        if model_type == 'random_forest':
            model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42)
        else:
            model = GradientBoostingRegressor(n_estimators=100, max_depth=5, random_state=42)

        model.fit(X_train_scaled, y_train)

        # Store model and scaler
        self.models[component_id] = model
        self.scalers[component_id] = scaler

        # Generate future dates
        last_date = hist['date'].max()
        future_dates = [last_date + timedelta(days=30 * (i + 1)) for i in range(self.forecast_horizon)]
        future_df = pd.DataFrame({'date': future_dates})

        # Create future features
        future_time_features = self.prepare_time_features(future_df['date'])

        # For future predictions, use last known values for lags
        last_values = demand_values[-3:]
        future_time_features['lag_1'] = np.concatenate([[last_values[-1]], np.zeros(self.forecast_horizon - 1)])
        future_time_features['lag_2'] = np.concatenate([[last_values[-2]], [last_values[-1]], np.zeros(self.forecast_horizon - 2)])
        future_time_features['lag_3'] = np.concatenate([last_values[::-1][:3], np.zeros(max(0, self.forecast_horizon - 3))])[:self.forecast_horizon]
        future_time_features['rolling_mean_3'] = np.mean(last_values)
        future_time_features['rolling_mean_6'] = np.mean(demand_values[-6:])

        # Predict iteratively (update lags with predictions)
        forecasts = []
        for i in range(self.forecast_horizon):
            X_future = future_time_features.iloc[[i]].values
            X_future_scaled = scaler.transform(X_future)
            pred = max(0, model.predict(X_future_scaled)[0])
            forecasts.append(pred)

            # Update lags for next prediction
            if i < self.forecast_horizon - 1:
                future_time_features.iloc[i + 1, future_time_features.columns.get_loc('lag_1')] = pred
                if i < self.forecast_horizon - 2:
                    future_time_features.iloc[i + 2, future_time_features.columns.get_loc('lag_2')] = pred
                if i < self.forecast_horizon - 3:
                    future_time_features.iloc[i + 3, future_time_features.columns.get_loc('lag_3')] = pred

        forecasts = np.array(forecasts)

        # Calculate prediction intervals using residuals
        train_pred = model.predict(X_train_scaled)
        residuals = y_train - train_pred
        residual_std = np.std(residuals)

        lower_bound = np.maximum(0, forecasts - 1.96 * residual_std)
        upper_bound = forecasts + 1.96 * residual_std

        return forecasts, lower_bound, upper_bound

    def forecast_component(
        self,
        component_id: str,
        demand_history: pd.DataFrame,
        component_info: Optional[pd.Series] = None,
        method: str = 'auto'
    ) -> ForecastResult:
        """
        Forecast demand for a single component.

        Args:
            component_id: Component identifier
            demand_history: DataFrame with demand history for this component
            component_info: Optional component characteristics
            method: 'auto', 'moving_average', 'exponential_smoothing', 'ml'

        Returns:
            ForecastResult object
        """
        # Get demand values
        hist = demand_history[demand_history['component_id'] == component_id].copy()
        hist = hist.sort_values('year_month')
        demand = hist['demand_quantity'].values

        if len(demand) == 0:
            # No history - use zero forecast
            return ForecastResult(
                component_id=component_id,
                historical_demand=[],
                forecasted_demand=[0] * self.forecast_horizon,
                forecast_dates=[],
                confidence_lower=[0] * self.forecast_horizon,
                confidence_upper=[1] * self.forecast_horizon,
                model_used='none',
                metrics={'rmse': 0, 'mae': 0, 'r2': 0},
                seasonality_detected=False,
                trend_direction='stable',
                forecast_horizon=self.forecast_horizon
            )

        # Detect patterns
        has_seasonality, seasonal_factors = self.detect_seasonality(demand)
        trend_direction, trend_slope = self.detect_trend(demand)

        # Choose method
        if method == 'auto':
            if len(demand) >= 24 and (has_seasonality or trend_direction != 'stable'):
                method = 'ml'
            elif len(demand) >= 12:
                method = 'exponential_smoothing'
            else:
                method = 'moving_average'

        # Generate forecast
        if method == 'ml':
            forecasts, lower, upper = self.ml_forecast(component_id, hist)
            model_used = 'random_forest'
        elif method == 'exponential_smoothing':
            forecasts = self.exponential_smoothing_forecast(demand)
            std = np.std(demand)
            lower = np.maximum(0, forecasts - 1.96 * std)
            upper = forecasts + 1.96 * std
            model_used = 'exponential_smoothing'
        else:
            forecasts = self.moving_average_forecast(demand)
            std = np.std(demand[-6:]) if len(demand) >= 6 else np.std(demand)
            lower = np.maximum(0, forecasts - 1.96 * std)
            upper = forecasts + 1.96 * std
            model_used = 'moving_average'

        # Generate forecast dates
        last_date = pd.to_datetime(hist['year_month'].max() + '-01')
        forecast_dates = [(last_date + timedelta(days=30 * (i + 1))).strftime('%Y-%m')
                         for i in range(self.forecast_horizon)]

        # Calculate metrics (using last 6 months as validation if available)
        if len(demand) >= 12:
            val_actual = demand[-6:]

            # Simple backtest: what would we have predicted 6 months ago?
            hist_for_backtest = demand[:-6]
            if method == 'ml' and len(hist_for_backtest) >= 18:
                backtest_pred = self.moving_average_forecast(hist_for_backtest)[:6]
            else:
                backtest_pred = np.full(6, np.mean(hist_for_backtest[-6:]))

            rmse = np.sqrt(mean_squared_error(val_actual, backtest_pred))
            mae = mean_absolute_error(val_actual, backtest_pred)
            r2 = max(0, r2_score(val_actual, backtest_pred)) if np.std(val_actual) > 0 else 0
        else:
            rmse, mae, r2 = 0, 0, 0

        result = ForecastResult(
            component_id=component_id,
            historical_demand=demand.tolist(),
            forecasted_demand=forecasts.tolist(),
            forecast_dates=forecast_dates,
            confidence_lower=lower.tolist(),
            confidence_upper=upper.tolist(),
            model_used=model_used,
            metrics={'rmse': round(rmse, 3), 'mae': round(mae, 3), 'r2': round(r2, 3)},
            seasonality_detected=has_seasonality,
            trend_direction=trend_direction,
            forecast_horizon=self.forecast_horizon
        )

        self.forecasts[component_id] = result
        return result

    def forecast_all(
        self,
        demand_history: pd.DataFrame,
        components_df: Optional[pd.DataFrame] = None,
        method: str = 'auto',
        progress_callback=None
    ) -> Dict[str, ForecastResult]:
        """
        Forecast demand for all components.

        Args:
            demand_history: DataFrame with all demand history
            components_df: Optional DataFrame with component info
            method: Forecasting method
            progress_callback: Optional callback for progress updates

        Returns:
            Dictionary of component_id -> ForecastResult
        """
        component_ids = demand_history['component_id'].unique()
        total = len(component_ids)

        results = {}
        for i, comp_id in enumerate(component_ids):
            comp_info = None
            if components_df is not None:
                comp_info = components_df[components_df['component_id'] == comp_id]
                if len(comp_info) > 0:
                    comp_info = comp_info.iloc[0]

            results[comp_id] = self.forecast_component(
                comp_id, demand_history, comp_info, method
            )

            if progress_callback:
                progress_callback((i + 1) / total)

        self.forecasts = results
        self.is_fitted = True
        return results

    def get_summary(self) -> ForecastSummary:
        """
        Get summary of all forecasts.

        Returns:
            ForecastSummary object
        """
        if not self.forecasts:
            return None

        total_forecasted = sum(
            sum(f.forecasted_demand) for f in self.forecasts.values()
        )

        accuracies = [f.metrics['r2'] for f in self.forecasts.values() if f.metrics['r2'] > 0]
        avg_accuracy = np.mean(accuracies) if accuracies else 0

        increasing = sum(1 for f in self.forecasts.values() if f.trend_direction == 'increasing')
        decreasing = sum(1 for f in self.forecasts.values() if f.trend_direction == 'decreasing')

        # High demand alerts (components with forecast > 150% of historical average)
        alerts = []
        for comp_id, forecast in self.forecasts.items():
            if forecast.historical_demand:
                hist_avg = np.mean(forecast.historical_demand)
                forecast_avg = np.mean(forecast.forecasted_demand)
                if hist_avg > 0 and forecast_avg > hist_avg * 1.5:
                    alerts.append(comp_id)

        return ForecastSummary(
            total_components=len(self.forecasts),
            total_forecasted_demand=round(total_forecasted, 1),
            avg_forecast_accuracy=round(avg_accuracy, 3),
            components_with_increasing_trend=increasing,
            components_with_decreasing_trend=decreasing,
            high_demand_alerts=alerts[:10]  # Top 10
        )

    def get_forecast_dataframe(self) -> pd.DataFrame:
        """
        Get all forecasts as a DataFrame.

        Returns:
            DataFrame with forecasts
        """
        if not self.forecasts:
            return pd.DataFrame()

        rows = []
        for comp_id, forecast in self.forecasts.items():
            for i, (date, demand, lower, upper) in enumerate(zip(
                forecast.forecast_dates,
                forecast.forecasted_demand,
                forecast.confidence_lower,
                forecast.confidence_upper
            )):
                rows.append({
                    'component_id': comp_id,
                    'forecast_month': date,
                    'forecasted_demand': round(demand, 2),
                    'confidence_lower': round(lower, 2),
                    'confidence_upper': round(upper, 2),
                    'model': forecast.model_used,
                    'trend': forecast.trend_direction,
                    'has_seasonality': forecast.seasonality_detected
                })

        return pd.DataFrame(rows)

    def get_component_forecast_chart_data(self, component_id: str) -> Dict:
        """
        Get chart data for a specific component.

        Args:
            component_id: Component to get data for

        Returns:
            Dictionary with chart data
        """
        if component_id not in self.forecasts:
            return {}

        forecast = self.forecasts[component_id]

        # Create historical dates (assuming monthly, going backwards)
        n_hist = len(forecast.historical_demand)
        hist_dates = [(datetime.now() - timedelta(days=30 * (n_hist - i))).strftime('%Y-%m')
                     for i in range(n_hist)]

        return {
            'historical_dates': hist_dates,
            'historical_demand': forecast.historical_demand,
            'forecast_dates': forecast.forecast_dates,
            'forecasted_demand': forecast.forecasted_demand,
            'confidence_lower': forecast.confidence_lower,
            'confidence_upper': forecast.confidence_upper,
            'trend': forecast.trend_direction,
            'seasonality': forecast.seasonality_detected,
            'model': forecast.model_used,
            'metrics': forecast.metrics
        }
