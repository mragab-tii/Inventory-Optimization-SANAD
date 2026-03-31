"""
Feature Engineering Module
Creates features from raw data for ML model training
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from sklearn.preprocessing import LabelEncoder, StandardScaler, MinMaxScaler
from dataclasses import dataclass
import warnings

warnings.filterwarnings('ignore')


@dataclass
class FeatureReport:
    """Report on feature engineering results"""
    original_features: int
    engineered_features: int
    total_features: int
    feature_names: List[str]
    categorical_encoded: List[str]
    numerical_scaled: List[str]
    features_created: Dict[str, str]


class FeatureEngineer:
    """
    Creates and transforms features for ML models:
    - Demand-based features (trend, seasonality, variability)
    - Categorical encoding (criticality, category)
    - Numerical scaling
    - Interaction features
    - Weibull-derived features
    """

    # Criticality encoding (ordinal)
    CRITICALITY_ENCODING = {
        'Flight Critical': 4,
        'Mission Critical': 3,
        'Essential': 2,
        'Non-Essential': 1
    }

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.label_encoders: Dict[str, LabelEncoder] = {}
        self.scalers: Dict[str, StandardScaler] = {}
        self.feature_report: Optional[FeatureReport] = None
        self.feature_names: List[str] = []

    def log(self, message: str):
        """Print message if verbose mode is on"""
        if self.verbose:
            print(f"[Feature Engineering] {message}")

    def create_demand_features(
        self,
        df: pd.DataFrame,
        demand_columns: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Create features from monthly demand columns

        Args:
            df: Input DataFrame
            demand_columns: Optional list of demand column names

        Features created:
        - demand_mean: Average monthly demand
        - demand_std: Standard deviation of demand
        - demand_cv: Coefficient of variation (std/mean)
        - demand_min: Minimum monthly demand
        - demand_max: Maximum monthly demand
        - demand_range: Max - Min
        - demand_trend: Slope of demand over time
        - demand_last_3_avg: Average of last 3 months
        - demand_first_3_avg: Average of first 3 months
        - demand_growth: (last_3_avg - first_3_avg) / first_3_avg
        - has_zero_demand: Binary flag if any month had zero demand
        - zero_demand_months: Count of months with zero demand
        - peak_month: Month with highest demand (1-12)
        - demand_seasonality: Ratio of Q4 to Q1 demand
        """
        self.log("Creating demand-based features")

        # Find demand columns
        if demand_columns is not None:
            demand_cols = [col for col in demand_columns if col in df.columns]
        else:
            demand_cols = [col for col in df.columns if col.startswith('demand_month')]
        demand_cols = sorted(demand_cols, key=lambda x: int(x.replace('demand_month', '')))

        if not demand_cols:
            self.log("  No demand columns found, skipping demand features")
            return df

        self.log(f"  Found {len(demand_cols)} demand columns")

        # Create demand matrix
        demand_matrix = df[demand_cols].values

        # Basic statistics
        df['demand_mean'] = np.mean(demand_matrix, axis=1)
        df['demand_std'] = np.std(demand_matrix, axis=1)
        df['demand_cv'] = np.where(
            df['demand_mean'] > 0,
            df['demand_std'] / df['demand_mean'],
            0
        )
        df['demand_min'] = np.min(demand_matrix, axis=1)
        df['demand_max'] = np.max(demand_matrix, axis=1)
        df['demand_range'] = df['demand_max'] - df['demand_min']

        # Trend calculation (linear regression slope)
        n_months = len(demand_cols)
        x = np.arange(n_months)
        x_mean = x.mean()

        trends = []
        for row in demand_matrix:
            y_mean = row.mean()
            numerator = np.sum((x - x_mean) * (row - y_mean))
            denominator = np.sum((x - x_mean) ** 2)
            slope = numerator / denominator if denominator != 0 else 0
            trends.append(slope)

        df['demand_trend'] = trends

        # Recent vs historical demand
        if n_months >= 6:
            df['demand_last_3_avg'] = np.mean(demand_matrix[:, -3:], axis=1)
            df['demand_first_3_avg'] = np.mean(demand_matrix[:, :3], axis=1)
            df['demand_growth'] = np.where(
                df['demand_first_3_avg'] > 0,
                (df['demand_last_3_avg'] - df['demand_first_3_avg']) / df['demand_first_3_avg'],
                0
            )
        else:
            df['demand_last_3_avg'] = df['demand_mean']
            df['demand_first_3_avg'] = df['demand_mean']
            df['demand_growth'] = 0

        # Zero demand analysis
        df['has_zero_demand'] = (demand_matrix == 0).any(axis=1).astype(int)
        df['zero_demand_months'] = (demand_matrix == 0).sum(axis=1)

        # Peak month (1-indexed)
        df['peak_month'] = np.argmax(demand_matrix, axis=1) + 1

        # Seasonality (Q4 vs Q1 ratio, if 12 months available)
        if n_months >= 12:
            q1_demand = np.sum(demand_matrix[:, :3], axis=1)
            q4_demand = np.sum(demand_matrix[:, -3:], axis=1)
            df['demand_seasonality'] = np.where(
                q1_demand > 0,
                q4_demand / q1_demand,
                1.0
            )
        else:
            df['demand_seasonality'] = 1.0

        self.log(f"  Created {14} demand features")

        return df

    def create_weibull_features(
        self,
        df: pd.DataFrame,
        beta_col: Optional[str] = None,
        eta_col: Optional[str] = None,
        flight_hours: int = 2000
    ) -> pd.DataFrame:
        """
        Create features from Weibull parameters

        Args:
            df: Input DataFrame
            beta_col: Column name for Weibull shape parameter (beta)
            eta_col: Column name for Weibull scale parameter (eta)
            flight_hours: Operating hours for failure probability calculation

        Features created:
        - failure_probability: P(failure) at given flight hours
        - failure_rate: Instantaneous failure rate
        - mtbf_estimate: Mean Time Between Failures estimate
        - reliability: R(t) = 1 - F(t)
        - wear_out_indicator: 1 if beta > 1 (increasing failure rate)
        """
        self.log("Creating Weibull-based features")

        # Check for Weibull columns - use provided names or try common alternatives
        if beta_col is None:
            beta_col = 'weibull_shape_beta' if 'weibull_shape_beta' in df.columns else 'weibull_shape'
        if eta_col is None:
            eta_col = 'weibull_scale_eta_hours' if 'weibull_scale_eta_hours' in df.columns else 'weibull_scale'

        if beta_col not in df.columns or eta_col not in df.columns:
            self.log(f"  Weibull columns not found ({beta_col}, {eta_col}), skipping")
            return df

        beta = df[beta_col].values
        eta = df[eta_col].values

        # Avoid division by zero
        eta = np.where(eta <= 0, 1, eta)
        beta = np.where(beta <= 0, 1, beta)

        t = flight_hours

        # Failure probability F(t) = 1 - exp(-(t/eta)^beta)
        df['failure_probability'] = 1 - np.exp(-((t / eta) ** beta))

        # Reliability R(t) = 1 - F(t)
        df['reliability'] = 1 - df['failure_probability']

        # Failure rate (hazard function) h(t) = (beta/eta) * (t/eta)^(beta-1)
        df['failure_rate'] = (beta / eta) * ((t / eta) ** (beta - 1))

        # MTBF estimate (mean of Weibull distribution)
        # MTBF = eta * Gamma(1 + 1/beta)
        from scipy.special import gamma
        df['mtbf_estimate'] = eta * gamma(1 + 1 / beta)

        # Wear-out indicator (beta > 1 means increasing failure rate)
        df['wear_out_indicator'] = (beta > 1).astype(int)

        # Early failure indicator (beta < 1 means decreasing failure rate)
        df['early_failure_indicator'] = (beta < 1).astype(int)

        self.log(f"  Created 6 Weibull features")

        return df

    def encode_criticality(
        self,
        df: pd.DataFrame,
        column: str = 'criticality'
    ) -> pd.DataFrame:
        """
        Encode criticality as ordinal feature

        Args:
            df: Input DataFrame
            column: Name of the criticality column

        Creates:
        - criticality_encoded: Ordinal encoding (1-4)
        - criticality_weight: Weight for service level calculation
        """
        self.log("Encoding criticality")

        if column not in df.columns:
            self.log(f"  Criticality column '{column}' not found")
            return df

        # Ordinal encoding
        df['criticality_encoded'] = df[column].map(self.CRITICALITY_ENCODING)

        # Fill unknown values with 'Essential' level
        df['criticality_encoded'] = df['criticality_encoded'].fillna(2)

        # Weight (same as encoded for now)
        df['criticality_weight'] = df['criticality_encoded']

        self.log("  Created criticality_encoded and criticality_weight")

        return df

    def encode_categorical(
        self,
        df: pd.DataFrame,
        columns: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Label encode categorical columns

        Args:
            df: Input DataFrame
            columns: Column(s) to encode - can be a string or list (default: category, system)

        Returns:
            DataFrame with encoded columns
        """
        self.log("Encoding categorical columns")

        if columns is None:
            columns = ['category', 'system']
        elif isinstance(columns, str):
            # Handle single column name passed as string
            columns = [columns]

        for col in columns:
            if col not in df.columns:
                continue

            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                df[f'{col}_encoded'] = self.label_encoders[col].fit_transform(
                    df[col].astype(str)
                )
            else:
                # Handle unseen labels
                le = self.label_encoders[col]
                df[f'{col}_encoded'] = df[col].astype(str).apply(
                    lambda x: le.transform([x])[0] if x in le.classes_ else -1
                )

            self.log(f"  Encoded {col} ({df[col].nunique()} unique values)")

        return df

    def create_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Create interaction features between important variables

        Features created:
        - cost_x_criticality: unit_cost * criticality_weight
        - lead_time_x_criticality: lead_time_days * criticality_weight
        - cost_x_lead_time: unit_cost * lead_time_days
        - demand_x_cost: demand_mean * unit_cost
        - demand_x_lead_time: demand_mean * lead_time_days
        - stock_coverage_days: current_stock / (demand_mean / 30)
        - stock_to_demand_ratio: current_stock / demand_mean
        - value_at_risk: unit_cost * demand_std * lead_time_days
        """
        self.log("Creating interaction features")

        # Ensure required columns exist
        required = ['unit_cost', 'lead_time_days', 'demand_mean']
        missing = [col for col in required if col not in df.columns]
        if missing:
            self.log(f"  Missing columns for interactions: {missing}")
            return df

        # Cost interactions
        if 'criticality_weight' in df.columns:
            df['cost_x_criticality'] = df['unit_cost'] * df['criticality_weight']
            df['lead_time_x_criticality'] = df['lead_time_days'] * df['criticality_weight']

        df['cost_x_lead_time'] = df['unit_cost'] * df['lead_time_days']

        # Demand interactions
        df['demand_x_cost'] = df['demand_mean'] * df['unit_cost']
        df['demand_x_lead_time'] = df['demand_mean'] * df['lead_time_days']

        # Stock coverage
        daily_demand = df['demand_mean'] / 30
        df['stock_coverage_days'] = np.where(
            daily_demand > 0,
            df['current_stock'] / daily_demand,
            999  # High value if no demand
        )

        df['stock_to_demand_ratio'] = np.where(
            df['demand_mean'] > 0,
            df['current_stock'] / df['demand_mean'],
            df['current_stock']
        )

        # Value at risk
        if 'demand_std' in df.columns:
            df['value_at_risk'] = df['unit_cost'] * df['demand_std'] * np.sqrt(df['lead_time_days'] / 30)

        self.log(f"  Created 8 interaction features")

        return df

    def create_abc_features(
        self,
        df: pd.DataFrame,
        value_col: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Create ABC classification features

        Args:
            df: Input DataFrame
            value_col: Column to use for value calculation (optional)

        Features created:
        - annual_value: unit_cost * total_annual_demand
        - value_rank: Rank by annual value (percentile)
        - abc_class: A (top 20%), B (next 30%), C (bottom 50%)
        - abc_encoded: A=3, B=2, C=1
        """
        self.log("Creating ABC classification features")

        # Calculate annual value
        if value_col and value_col in df.columns:
            df['annual_value'] = df['unit_cost'] * df[value_col]
        elif 'total_annual_demand' in df.columns:
            df['annual_value'] = df['unit_cost'] * df['total_annual_demand']
        elif 'demand_mean' in df.columns:
            df['annual_value'] = df['unit_cost'] * df['demand_mean'] * 12
        else:
            df['annual_value'] = df['unit_cost'] * df['current_stock']

        # Rank by value (percentile)
        df['value_rank'] = df['annual_value'].rank(pct=True)

        # ABC classification
        def classify_abc(rank):
            if rank >= 0.8:
                return 'A'
            elif rank >= 0.5:
                return 'B'
            else:
                return 'C'

        df['abc_class'] = df['value_rank'].apply(classify_abc)
        df['abc_encoded'] = df['abc_class'].map({'A': 3, 'B': 2, 'C': 1})

        self.log("  Created ABC classification features")

        return df

    def scale_numerical_features(
        self,
        df: pd.DataFrame,
        columns: Optional[List[str]] = None,
        method: str = 'standard',
        inplace: bool = True
    ) -> pd.DataFrame:
        """
        Scale numerical features

        Args:
            df: Input DataFrame
            columns: Columns to scale (default: auto-detect all numeric)
            method: 'standard' (z-score) or 'minmax' (0-1)
            inplace: If True, replace original columns; if False, add _scaled suffix

        Returns:
            DataFrame with scaled columns
        """
        self.log(f"Scaling numerical features using {method} method")

        if columns is None:
            # Auto-detect numerical columns to scale
            exclude = ['component_id', 'criticality', 'category', 'system',
                       'abc_class', 'component_name']
            columns = [col for col in df.select_dtypes(include=[np.number]).columns
                       if col not in exclude and not col.endswith('_encoded')]

        for col in columns:
            if col not in df.columns:
                continue

            output_col = col if inplace else f'{col}_scaled'

            if method == 'standard':
                if col not in self.scalers:
                    self.scalers[col] = StandardScaler()
                    df[output_col] = self.scalers[col].fit_transform(
                        df[[col]].values
                    ).flatten()
                else:
                    df[output_col] = self.scalers[col].transform(
                        df[[col]].values
                    ).flatten()

            elif method == 'minmax':
                if col not in self.scalers:
                    self.scalers[col] = MinMaxScaler()
                    df[output_col] = self.scalers[col].fit_transform(
                        df[[col]].values
                    ).flatten()
                else:
                    df[output_col] = self.scalers[col].transform(
                        df[[col]].values
                    ).flatten()

        self.log(f"  Scaled {len(columns)} columns")

        return df

    def select_features_for_training(self, df: pd.DataFrame,
                                      target: str = 'total_annual_demand',
                                      include_scaled: bool = False) -> Tuple[pd.DataFrame, List[str]]:
        """
        Select features for model training

        Args:
            df: Input DataFrame with all features
            target: Target variable name
            include_scaled: Whether to include scaled versions

        Returns:
            Tuple of (feature DataFrame, list of feature names)
        """
        self.log(f"Selecting features for training (target: {target})")

        # Define feature groups
        demand_features = [
            'demand_mean', 'demand_std', 'demand_cv', 'demand_min', 'demand_max',
            'demand_range', 'demand_trend', 'demand_last_3_avg', 'demand_growth',
            'has_zero_demand', 'zero_demand_months', 'demand_seasonality'
        ]

        weibull_features = [
            'failure_probability', 'reliability', 'failure_rate',
            'mtbf_estimate', 'wear_out_indicator'
        ]

        base_features = [
            'unit_cost', 'current_stock', 'lead_time_days',
            'criticality_encoded', 'category_encoded', 'system_encoded'
        ]

        interaction_features = [
            'cost_x_criticality', 'lead_time_x_criticality', 'cost_x_lead_time',
            'demand_x_cost', 'demand_x_lead_time', 'stock_coverage_days',
            'stock_to_demand_ratio', 'value_at_risk'
        ]

        abc_features = ['value_rank', 'abc_encoded']

        # Combine all features
        all_features = (demand_features + weibull_features + base_features +
                        interaction_features + abc_features)

        # Filter to existing columns
        available_features = [f for f in all_features if f in df.columns]

        # Add scaled versions if requested
        if include_scaled:
            scaled_features = [f'{f}_scaled' for f in available_features
                               if f'{f}_scaled' in df.columns]
            available_features.extend(scaled_features)

        # Remove target if in features
        if target in available_features:
            available_features.remove(target)

        self.feature_names = available_features
        self.log(f"  Selected {len(available_features)} features")

        return df[available_features], available_features

    def engineer_features(self, df: pd.DataFrame,
                          flight_hours: int = 2000,
                          scale_features: bool = True) -> Tuple[pd.DataFrame, FeatureReport]:
        """
        Run complete feature engineering pipeline

        Args:
            df: Input DataFrame
            flight_hours: Annual flight hours for Weibull calculations
            scale_features: Whether to scale numerical features

        Returns:
            Tuple of (engineered DataFrame, feature report)
        """
        self.log("=" * 50)
        self.log("Starting feature engineering pipeline")
        self.log("=" * 50)

        original_features = len(df.columns)
        features_created = {}

        # Step 1: Demand features
        df = self.create_demand_features(df)
        features_created['demand'] = 'Created 14 demand-based features'

        # Step 2: Weibull features
        df = self.create_weibull_features(df, flight_hours)
        features_created['weibull'] = 'Created 6 Weibull-based features'

        # Step 3: Encode criticality
        df = self.encode_criticality(df)
        features_created['criticality'] = 'Encoded criticality (ordinal)'

        # Step 4: Encode categoricals
        df = self.encode_categorical(df)
        features_created['categorical'] = 'Label encoded category, system'

        # Step 5: Interaction features
        df = self.create_interaction_features(df)
        features_created['interaction'] = 'Created 8 interaction features'

        # Step 6: ABC classification
        df = self.create_abc_features(df)
        features_created['abc'] = 'Created ABC classification features'

        # Step 7: Scale features
        scaled_cols = []
        if scale_features:
            cols_to_scale = [
                'unit_cost', 'lead_time_days', 'demand_mean', 'demand_std',
                'failure_rate', 'mtbf_estimate'
            ]
            cols_to_scale = [c for c in cols_to_scale if c in df.columns]
            df = self.scale_numerical_features(df, columns=cols_to_scale)
            scaled_cols = [f'{c}_scaled' for c in cols_to_scale]
            features_created['scaling'] = f'Scaled {len(cols_to_scale)} features'

        # Create report
        self.feature_report = FeatureReport(
            original_features=original_features,
            engineered_features=len(df.columns) - original_features,
            total_features=len(df.columns),
            feature_names=list(df.columns),
            categorical_encoded=list(self.label_encoders.keys()),
            numerical_scaled=scaled_cols,
            features_created=features_created
        )

        self.log("=" * 50)
        self.log(f"Feature engineering complete: {len(df.columns)} total features")
        self.log(f"  Original: {original_features}")
        self.log(f"  Created: {len(df.columns) - original_features}")
        self.log("=" * 50)

        return df, self.feature_report

    def get_feature_summary(self) -> Dict:
        """Get feature engineering summary as dictionary"""
        if self.feature_report is None:
            return {}

        return {
            'original_features': self.feature_report.original_features,
            'engineered_features': self.feature_report.engineered_features,
            'total_features': self.feature_report.total_features,
            'categorical_encoded': self.feature_report.categorical_encoded,
            'numerical_scaled': self.feature_report.numerical_scaled,
            'features_created': self.feature_report.features_created
        }
