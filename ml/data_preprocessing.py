"""
Data Preprocessing Module
Handles data loading, cleaning, null handling, duplicate removal, and validation
"""

import pandas as pd
import numpy as np
from typing import Tuple, List, Dict, Optional
from dataclasses import dataclass
import warnings

warnings.filterwarnings('ignore')


@dataclass
class DataQualityReport:
    """Report on data quality metrics"""
    total_rows: int
    total_columns: int
    duplicates_found: int
    duplicates_removed: int
    null_counts: Dict[str, int]
    null_filled: Dict[str, int]
    outliers_detected: Dict[str, int]
    data_types: Dict[str, str]
    issues: List[str]
    warnings: List[str]

    @property
    def original_rows(self) -> int:
        """Alias for total_rows for convenience"""
        return self.total_rows

    @property
    def nulls_filled(self) -> int:
        """Total number of null values filled"""
        return sum(self.null_filled.values()) if self.null_filled else 0

    @property
    def outliers_removed(self) -> int:
        """Total number of outliers detected"""
        return sum(self.outliers_detected.values()) if self.outliers_detected else 0


class DataPreprocessor:
    """
    Handles all data preprocessing tasks:
    - Loading data
    - Removing duplicates
    - Handling NULL/NaN values
    - Fixing data types
    - Validating data quality
    - Removing outliers
    """

    # Expected columns and their types
    EXPECTED_COLUMNS = {
        'component_id': 'str',
        'component_name': 'str',
        'category': 'str',
        'system': 'str',
        'criticality': 'str',
        'unit_cost': 'float',
        'current_stock': 'int',
        'lead_time_days': 'int',
        'weibull_shape_beta': 'float',
        'weibull_scale_eta_hours': 'float',
    }

    # Columns that might have alternative names
    COLUMN_ALIASES = {
        'weibull_shape': 'weibull_shape_beta',
        'weibull_scale': 'weibull_scale_eta_hours',
    }

    # Valid criticality values
    VALID_CRITICALITIES = [
        'Flight Critical',
        'Mission Critical',
        'Essential',
        'Non-Essential'
    ]

    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.quality_report: Optional[DataQualityReport] = None
        self.original_shape: Optional[Tuple[int, int]] = None
        self.processed_df: Optional[pd.DataFrame] = None

    def log(self, message: str):
        """Print message if verbose mode is on"""
        if self.verbose:
            print(f"[Preprocessing] {message}")

    def load_data(self, file_path: str) -> pd.DataFrame:
        """
        Load data from CSV file

        Args:
            file_path: Path to CSV file

        Returns:
            Loaded DataFrame
        """
        self.log(f"Loading data from {file_path}")

        df = pd.read_csv(file_path)
        self.original_shape = df.shape

        self.log(f"Loaded {df.shape[0]} rows, {df.shape[1]} columns")

        return df

    def load_from_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Load data from existing DataFrame

        Args:
            df: Input DataFrame

        Returns:
            Copy of DataFrame
        """
        self.log(f"Loading from DataFrame: {df.shape[0]} rows, {df.shape[1]} columns")
        self.original_shape = df.shape
        return df.copy()

    def standardize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Standardize column names (handle aliases)

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with standardized column names
        """
        self.log("Standardizing column names")

        # Rename alias columns
        rename_map = {}
        for alias, standard in self.COLUMN_ALIASES.items():
            if alias in df.columns and standard not in df.columns:
                rename_map[alias] = standard
                self.log(f"  Renaming '{alias}' to '{standard}'")

        if rename_map:
            df = df.rename(columns=rename_map)

        return df

    def remove_duplicates(self, df: pd.DataFrame,
                          subset: List[str] = None) -> Tuple[pd.DataFrame, int]:
        """
        Remove duplicate rows

        Args:
            df: Input DataFrame
            subset: Columns to consider for duplicates (default: component_id)

        Returns:
            Tuple of (cleaned DataFrame, number of duplicates removed)
        """
        if subset is None:
            subset = ['component_id'] if 'component_id' in df.columns else None

        initial_rows = len(df)

        if subset:
            df = df.drop_duplicates(subset=subset, keep='first')
        else:
            df = df.drop_duplicates(keep='first')

        removed = initial_rows - len(df)

        if removed > 0:
            self.log(f"Removed {removed} duplicate rows")
        else:
            self.log("No duplicates found")

        return df, removed

    def handle_null_values(self, df: pd.DataFrame,
                           strategy: str = 'smart') -> Tuple[pd.DataFrame, Dict[str, int]]:
        """
        Handle NULL/NaN values

        Args:
            df: Input DataFrame
            strategy: 'smart' (column-specific), 'drop', 'fill_zero', 'fill_mean'

        Returns:
            Tuple of (cleaned DataFrame, dict of columns and nulls filled)
        """
        self.log(f"Handling NULL values with strategy: {strategy}")

        null_counts_before = df.isnull().sum().to_dict()
        nulls_filled = {}

        if strategy == 'drop':
            # Drop rows with any null values
            df = df.dropna()

        elif strategy == 'fill_zero':
            # Fill all nulls with 0
            df = df.fillna(0)

        elif strategy == 'fill_mean':
            # Fill numerical columns with mean
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())

        elif strategy == 'smart':
            # Smart strategy: different approach per column type
            for col in df.columns:
                null_count = df[col].isnull().sum()

                if null_count == 0:
                    continue

                # Determine fill strategy based on column
                if col in ['component_id']:
                    # Drop rows with null IDs
                    df = df.dropna(subset=[col])
                    nulls_filled[col] = null_count

                elif col in ['component_name']:
                    # Fill with component_id
                    df[col] = df[col].fillna(df['component_id'])
                    nulls_filled[col] = null_count

                elif col in ['category', 'system']:
                    # Fill with 'Unknown'
                    df[col] = df[col].fillna('Unknown')
                    nulls_filled[col] = null_count

                elif col == 'criticality':
                    # Fill with most common criticality
                    most_common = df[col].mode()[0] if len(df[col].mode()) > 0 else 'Essential'
                    df[col] = df[col].fillna(most_common)
                    nulls_filled[col] = null_count

                elif col in ['unit_cost', 'weibull_shape_beta', 'weibull_scale_eta_hours']:
                    # Fill with median (more robust than mean)
                    df[col] = df[col].fillna(df[col].median())
                    nulls_filled[col] = null_count

                elif col in ['current_stock', 'lead_time_days']:
                    # Fill with median, rounded to int
                    median_val = int(df[col].median()) if not pd.isna(df[col].median()) else 0
                    df[col] = df[col].fillna(median_val)
                    nulls_filled[col] = null_count

                elif col.startswith('demand_month'):
                    # Fill demand with 0 (no demand recorded)
                    df[col] = df[col].fillna(0)
                    nulls_filled[col] = null_count

                elif col == 'total_annual_demand':
                    # Calculate from monthly demands if possible
                    demand_cols = [c for c in df.columns if c.startswith('demand_month')]
                    if demand_cols:
                        df[col] = df[col].fillna(df[demand_cols].sum(axis=1))
                    else:
                        df[col] = df[col].fillna(0)
                    nulls_filled[col] = null_count

                else:
                    # Default: fill numeric with median, categorical with mode
                    if df[col].dtype in ['float64', 'int64']:
                        df[col] = df[col].fillna(df[col].median())
                    else:
                        mode_val = df[col].mode()[0] if len(df[col].mode()) > 0 else 'Unknown'
                        df[col] = df[col].fillna(mode_val)
                    nulls_filled[col] = null_count

        # Log results
        total_filled = sum(nulls_filled.values())
        if total_filled > 0:
            self.log(f"  Filled {total_filled} NULL values across {len(nulls_filled)} columns")
            for col, count in nulls_filled.items():
                self.log(f"    - {col}: {count} nulls filled")
        else:
            self.log("  No NULL values found")

        return df, nulls_filled

    def fix_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Ensure correct data types for all columns

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with corrected data types
        """
        self.log("Fixing data types")

        # String columns
        string_cols = ['component_id', 'component_name', 'category', 'system', 'criticality']
        for col in string_cols:
            if col in df.columns:
                df[col] = df[col].astype(str)

        # Float columns
        float_cols = ['unit_cost', 'weibull_shape_beta', 'weibull_scale_eta_hours']
        for col in float_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')

        # Integer columns
        int_cols = ['current_stock', 'lead_time_days', 'total_annual_demand']
        for col in int_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

        # Demand month columns
        demand_cols = [col for col in df.columns if col.startswith('demand_month')]
        for col in demand_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

        return df

    def validate_data(self, df: pd.DataFrame) -> Tuple[bool, List[str], List[str]]:
        """
        Validate data quality and business rules

        Args:
            df: Input DataFrame

        Returns:
            Tuple of (is_valid, list of issues, list of warnings)
        """
        self.log("Validating data")

        issues = []
        warnings_list = []

        # Check for required columns
        required_cols = ['component_id', 'criticality', 'unit_cost', 'current_stock', 'lead_time_days']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            issues.append(f"Missing required columns: {missing_cols}")

        # Check for empty dataframe
        if len(df) == 0:
            issues.append("DataFrame is empty")

        # Validate criticality values
        if 'criticality' in df.columns:
            invalid_crit = df[~df['criticality'].isin(self.VALID_CRITICALITIES)]['criticality'].unique()
            if len(invalid_crit) > 0:
                warnings_list.append(f"Invalid criticality values found: {list(invalid_crit)}")

        # Validate numerical ranges
        if 'unit_cost' in df.columns:
            if (df['unit_cost'] < 0).any():
                issues.append("Negative unit_cost values found")
            if (df['unit_cost'] == 0).any():
                warnings_list.append("Zero unit_cost values found")

        if 'current_stock' in df.columns:
            if (df['current_stock'] < 0).any():
                issues.append("Negative current_stock values found")

        if 'lead_time_days' in df.columns:
            if (df['lead_time_days'] < 0).any():
                issues.append("Negative lead_time_days values found")
            if (df['lead_time_days'] > 365).any():
                warnings_list.append("Lead time > 365 days found")

        if 'weibull_shape_beta' in df.columns:
            if (df['weibull_shape_beta'] <= 0).any():
                warnings_list.append("Weibull shape (beta) <= 0 found")

        if 'weibull_scale_eta_hours' in df.columns:
            if (df['weibull_scale_eta_hours'] <= 0).any():
                warnings_list.append("Weibull scale (eta) <= 0 found")

        # Log results
        is_valid = len(issues) == 0

        if is_valid:
            self.log("  Data validation PASSED")
        else:
            self.log("  Data validation FAILED")
            for issue in issues:
                self.log(f"    ERROR: {issue}")

        for warning in warnings_list:
            self.log(f"    WARNING: {warning}")

        return is_valid, issues, warnings_list

    def detect_outliers(self, df: pd.DataFrame,
                        columns: List[str] = None,
                        method: str = 'iqr',
                        threshold: float = 1.5) -> Dict[str, int]:
        """
        Detect outliers in numerical columns

        Args:
            df: Input DataFrame
            columns: Columns to check (default: all numerical)
            method: 'iqr' (Interquartile Range) or 'zscore'
            threshold: IQR multiplier or z-score threshold

        Returns:
            Dictionary of column names and outlier counts
        """
        self.log(f"Detecting outliers using {method} method")

        if columns is None:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()

        outliers = {}

        for col in columns:
            if col not in df.columns:
                continue

            if method == 'iqr':
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                outlier_mask = (df[col] < lower_bound) | (df[col] > upper_bound)

            elif method == 'zscore':
                mean = df[col].mean()
                std = df[col].std()
                if std > 0:
                    z_scores = np.abs((df[col] - mean) / std)
                    outlier_mask = z_scores > threshold
                else:
                    outlier_mask = pd.Series([False] * len(df))

            outlier_count = outlier_mask.sum()
            if outlier_count > 0:
                outliers[col] = outlier_count
                self.log(f"  {col}: {outlier_count} outliers")

        return outliers

    def remove_outliers(self, df: pd.DataFrame,
                        columns: List[str] = None,
                        method: str = 'iqr',
                        threshold: float = 1.5) -> Tuple[pd.DataFrame, int]:
        """
        Remove outlier rows

        Args:
            df: Input DataFrame
            columns: Columns to check
            method: 'iqr' or 'zscore'
            threshold: IQR multiplier or z-score threshold

        Returns:
            Tuple of (cleaned DataFrame, rows removed)
        """
        if columns is None:
            columns = ['unit_cost', 'lead_time_days']

        initial_rows = len(df)
        mask = pd.Series([True] * len(df))

        for col in columns:
            if col not in df.columns:
                continue

            if method == 'iqr':
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - threshold * IQR
                upper_bound = Q3 + threshold * IQR
                col_mask = (df[col] >= lower_bound) & (df[col] <= upper_bound)

            elif method == 'zscore':
                mean = df[col].mean()
                std = df[col].std()
                if std > 0:
                    z_scores = np.abs((df[col] - mean) / std)
                    col_mask = z_scores <= threshold
                else:
                    col_mask = pd.Series([True] * len(df))

            mask = mask & col_mask

        df = df[mask]
        removed = initial_rows - len(df)

        self.log(f"Removed {removed} outlier rows")

        return df, removed

    def preprocess(self, df: pd.DataFrame,
                   remove_duplicates: bool = True,
                   handle_nulls: bool = True,
                   null_strategy: str = 'smart',
                   fix_types: bool = True,
                   remove_outliers: bool = False,
                   validate: bool = True) -> Tuple[pd.DataFrame, DataQualityReport]:
        """
        Run complete preprocessing pipeline

        Args:
            df: Input DataFrame
            remove_duplicates: Whether to remove duplicates
            handle_nulls: Whether to handle NULL values
            null_strategy: Strategy for handling nulls
            fix_types: Whether to fix data types
            remove_outliers: Whether to remove outliers
            validate: Whether to validate data

        Returns:
            Tuple of (preprocessed DataFrame, quality report)
        """
        self.log("=" * 50)
        self.log("Starting preprocessing pipeline")
        self.log("=" * 50)

        # Initialize tracking
        issues = []
        warnings_list = []
        null_counts = df.isnull().sum().to_dict()
        nulls_filled = {}
        duplicates_found = df.duplicated().sum()
        duplicates_removed = 0
        outliers_detected = {}

        # Step 1: Standardize column names
        df = self.standardize_column_names(df)

        # Step 2: Remove duplicates
        if remove_duplicates:
            df, duplicates_removed = self.remove_duplicates(df)

        # Step 3: Handle NULL values
        if handle_nulls:
            df, nulls_filled = self.handle_null_values(df, strategy=null_strategy)

        # Step 4: Fix data types
        if fix_types:
            df = self.fix_data_types(df)

        # Step 5: Detect/remove outliers
        outliers_detected = self.detect_outliers(df)
        if remove_outliers:
            df, _ = self.remove_outliers(df)

        # Step 6: Validate
        if validate:
            is_valid, val_issues, val_warnings = self.validate_data(df)
            issues.extend(val_issues)
            warnings_list.extend(val_warnings)

        # Create quality report
        self.quality_report = DataQualityReport(
            total_rows=len(df),
            total_columns=len(df.columns),
            duplicates_found=duplicates_found,
            duplicates_removed=duplicates_removed,
            null_counts=null_counts,
            null_filled=nulls_filled,
            outliers_detected=outliers_detected,
            data_types={col: str(df[col].dtype) for col in df.columns},
            issues=issues,
            warnings=warnings_list
        )

        self.processed_df = df

        self.log("=" * 50)
        self.log(f"Preprocessing complete: {len(df)} rows, {len(df.columns)} columns")
        self.log("=" * 50)

        return df, self.quality_report

    def get_summary(self) -> Dict:
        """Get preprocessing summary as dictionary"""
        if self.quality_report is None:
            return {}

        return {
            'original_rows': self.original_shape[0] if self.original_shape else 0,
            'original_columns': self.original_shape[1] if self.original_shape else 0,
            'final_rows': self.quality_report.total_rows,
            'final_columns': self.quality_report.total_columns,
            'duplicates_removed': self.quality_report.duplicates_removed,
            'nulls_filled': sum(self.quality_report.null_filled.values()),
            'outliers_detected': sum(self.quality_report.outliers_detected.values()),
            'issues': self.quality_report.issues,
            'warnings': self.quality_report.warnings
        }
