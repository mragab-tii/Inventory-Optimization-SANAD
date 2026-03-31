"""
Inventory Optimization Engine
Python port of MATLAB inventory optimization algorithm
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import json


@dataclass
class OptimizationParameters:
    """Parameters for inventory optimization"""
    target_service_level: float = 0.95
    holding_cost_rate: float = 0.20
    annual_flight_hours: int = 2000
    stockout_penalty_multiplier: float = 10.0


@dataclass
class ComponentResult:
    """Optimization result for a single component"""
    component_id: str
    component_name: str
    category: str
    system: str
    criticality: str
    unit_cost: float
    current_stock: int
    lead_time_days: int
    weibull_shape: float
    weibull_scale: float

    # Calculated values
    failure_rate: float
    expected_demand: float
    demand_std: float
    safety_stock: float
    reorder_point: float
    order_up_to_level: float
    optimal_stock: int
    stock_change: int
    current_value: float
    optimal_value: float
    value_change: float
    component_service_level: float
    criticality_weight: float


class InventoryOptimizer:
    """
    Multi-objective inventory optimization system for aerospace components.
    Implements Weibull-based failure rate analysis and Pareto frontier construction.
    """

    CRITICALITY_WEIGHTS = {
        'Flight Critical': 4.0,
        'Mission Critical': 3.0,
        'Essential': 2.0,
        'Non-Essential': 1.0
    }

    def __init__(self, params: OptimizationParameters = None):
        self.params = params or OptimizationParameters()
        self.components_data: Optional[pd.DataFrame] = None
        self.results: List[ComponentResult] = []
        self.pareto_frontier: List[Dict] = []
        self.service_level_curve: List[Dict] = []

    def load_data(self, csv_path: str) -> pd.DataFrame:
        """Load component data from CSV file"""
        df = pd.read_csv(csv_path)

        # Handle column name variations
        column_mapping = {
            'weibull_shape_beta': 'weibull_shape',
            'weibull_scale_eta_hours': 'weibull_scale'
        }

        for old_name, new_name in column_mapping.items():
            if old_name in df.columns and new_name not in df.columns:
                df = df.rename(columns={old_name: new_name})

        # Validate required columns
        required_columns = [
            'component_id', 'criticality', 'unit_cost', 'current_stock',
            'lead_time_days', 'weibull_shape', 'weibull_scale'
        ]

        missing = [col for col in required_columns if col not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")

        self.components_data = df
        return df

    def calculate_weibull_failure_rate(self, beta: float, eta: float, t: float) -> float:
        """
        Calculate failure rate using Weibull distribution.

        Formula: F(t) = 1 - exp(-(t/eta)^beta)
        Lambda = -ln(1 - F(t))

        Args:
            beta: Shape parameter (wear-out pattern)
            eta: Scale parameter (characteristic life in hours)
            t: Operating time (flight hours)

        Returns:
            Failure rate (probability of failure)
        """
        if eta <= 0 or t <= 0:
            return 0.0

        # Calculate cumulative failure probability
        F_t = 1 - np.exp(-((t / eta) ** beta))

        # Ensure F_t is in valid range for log
        F_t = np.clip(F_t, 1e-10, 1 - 1e-10)

        # Calculate failure rate
        failure_rate = -np.log(1 - F_t)

        return failure_rate

    def calculate_safety_stock(self, z_alpha: float, demand_std: float,
                                lead_time_days: int) -> float:
        """
        Calculate safety stock using classical inventory theory.

        Formula: ss = z_alpha * sigma * sqrt(lead_time / 365)

        Args:
            z_alpha: Z-score for target service level
            demand_std: Standard deviation of demand
            lead_time_days: Lead time in days

        Returns:
            Safety stock quantity
        """
        lead_time_factor = np.sqrt(lead_time_days / 365.0)
        safety_stock = z_alpha * demand_std * lead_time_factor
        return max(0, safety_stock)

    def get_criticality_weight(self, criticality: str) -> float:
        """Get criticality weight for service level calculation"""
        return self.CRITICALITY_WEIGHTS.get(criticality, 1.0)

    def optimize_component(self, row: pd.Series, service_level: float) -> ComponentResult:
        """
        Optimize inventory for a single component.

        Args:
            row: Component data row
            service_level: Target service level (0.80 - 0.99)

        Returns:
            ComponentResult with optimization details
        """
        # Extract component data
        component_id = str(row['component_id'])
        component_name = str(row.get('component_name', component_id))
        category = str(row.get('category', 'Unknown'))
        system = str(row.get('system', 'Unknown'))
        criticality = str(row['criticality'])
        unit_cost = float(row['unit_cost'])
        current_stock = int(row['current_stock'])
        lead_time_days = int(row['lead_time_days'])
        beta = float(row['weibull_shape'])
        eta = float(row['weibull_scale'])

        # Get criticality weight
        crit_weight = self.get_criticality_weight(criticality)

        # Adjust service level based on criticality
        adjusted_service_level = min(0.999, service_level + (crit_weight - 1) * 0.01)

        # Calculate z-score for adjusted service level
        z_alpha = stats.norm.ppf(adjusted_service_level)

        # Calculate failure rate
        failure_rate = self.calculate_weibull_failure_rate(
            beta, eta, self.params.annual_flight_hours
        )

        # Calculate expected annual demand based on failure rate
        # Higher failure rate = more replacements needed
        expected_demand = max(1, failure_rate * 10)  # Scale factor for realistic demand

        # Calculate demand standard deviation (assume Poisson-like variance)
        demand_std = np.sqrt(expected_demand) * 1.5

        # Calculate safety stock
        safety_stock = self.calculate_safety_stock(z_alpha, demand_std, lead_time_days)

        # Calculate reorder point
        # r = mean_demand_during_lead_time + safety_stock
        daily_demand = expected_demand / 365.0
        mean_lead_time_demand = daily_demand * lead_time_days
        reorder_point = mean_lead_time_demand + safety_stock

        # Calculate order-up-to level (S)
        # S = r + expected_demand_during_lead_time
        order_up_to_level = reorder_point + mean_lead_time_demand

        # Round to integer for practical stock levels
        optimal_stock = max(1, int(np.ceil(order_up_to_level)))

        # Apply criticality adjustment
        if criticality == 'Flight Critical':
            optimal_stock = max(optimal_stock, int(np.ceil(optimal_stock * 1.2)))
        elif criticality == 'Mission Critical':
            optimal_stock = max(optimal_stock, int(np.ceil(optimal_stock * 1.1)))

        # Calculate stock change
        stock_change = optimal_stock - current_stock

        # Calculate inventory values
        current_value = current_stock * unit_cost
        optimal_value = optimal_stock * unit_cost
        value_change = optimal_value - current_value

        # Calculate component-level service level achieved
        if optimal_stock > 0:
            component_sl = 1 - stats.poisson.sf(optimal_stock, expected_demand)
            component_sl = min(0.999, max(0.5, component_sl))
        else:
            component_sl = 0.5

        return ComponentResult(
            component_id=component_id,
            component_name=component_name,
            category=category,
            system=system,
            criticality=criticality,
            unit_cost=unit_cost,
            current_stock=current_stock,
            lead_time_days=lead_time_days,
            weibull_shape=beta,
            weibull_scale=eta,
            failure_rate=failure_rate,
            expected_demand=expected_demand,
            demand_std=demand_std,
            safety_stock=safety_stock,
            reorder_point=reorder_point,
            order_up_to_level=order_up_to_level,
            optimal_stock=optimal_stock,
            stock_change=stock_change,
            current_value=current_value,
            optimal_value=optimal_value,
            value_change=value_change,
            component_service_level=component_sl,
            criticality_weight=crit_weight
        )

    def run_optimization(self, service_level: float = None) -> List[ComponentResult]:
        """
        Run optimization for all components at a given service level.

        Args:
            service_level: Target service level (default from params)

        Returns:
            List of ComponentResult objects
        """
        if self.components_data is None:
            raise ValueError("No data loaded. Call load_data() first.")

        sl = service_level or self.params.target_service_level

        results = []
        for _, row in self.components_data.iterrows():
            result = self.optimize_component(row, sl)
            results.append(result)

        self.results = results
        return results

    def build_service_level_curve(self,
                                   service_levels: List[float] = None) -> List[Dict]:
        """
        Build service level vs cost curve by running optimization at multiple levels.

        Args:
            service_levels: List of service levels to evaluate

        Returns:
            List of dictionaries with service level and cost data
        """
        if service_levels is None:
            service_levels = [0.80 + i * 0.01 for i in range(20)]  # 0.80 to 0.99

        curve_data = []

        for sl in service_levels:
            results = self.run_optimization(sl)

            total_optimal_value = sum(r.optimal_value for r in results)
            total_current_value = sum(r.current_value for r in results)

            # Calculate weighted service level
            total_weight = sum(r.criticality_weight for r in results)
            weighted_sl = sum(
                r.component_service_level * r.criticality_weight
                for r in results
            ) / total_weight if total_weight > 0 else sl

            # Calculate holding cost
            holding_cost = total_optimal_value * self.params.holding_cost_rate

            # Calculate stockout penalty (estimated)
            stockout_risk = 1 - weighted_sl
            stockout_penalty = stockout_risk * total_optimal_value * self.params.stockout_penalty_multiplier

            total_cost = total_optimal_value + holding_cost + stockout_penalty

            curve_data.append({
                'target_service_level': sl,
                'achieved_service_level': weighted_sl,
                'total_inventory_value': total_optimal_value,
                'holding_cost': holding_cost,
                'stockout_penalty': stockout_penalty,
                'total_cost': total_cost,
                'value_change_from_current': total_optimal_value - total_current_value
            })

        self.service_level_curve = curve_data
        return curve_data

    def build_pareto_frontier(self) -> List[Dict]:
        """
        Construct Pareto frontier from service level curve.
        Finds non-dominated solutions trading off cost vs service level.

        Returns:
            List of Pareto-optimal solutions
        """
        if not self.service_level_curve:
            self.build_service_level_curve()

        # Extract points: (cost, -service_level) for minimization
        # We want to minimize cost and maximize service level (minimize -SL)
        points = [
            (d['total_cost'], -d['achieved_service_level'], d)
            for d in self.service_level_curve
        ]

        pareto_points = []

        for i, (cost_i, neg_sl_i, data_i) in enumerate(points):
            is_dominated = False

            for j, (cost_j, neg_sl_j, _) in enumerate(points):
                if i == j:
                    continue

                # Check if point j dominates point i
                # j dominates i if j is better in at least one objective
                # and no worse in all objectives
                if (cost_j <= cost_i and neg_sl_j <= neg_sl_i and
                    (cost_j < cost_i or neg_sl_j < neg_sl_i)):
                    is_dominated = True
                    break

            if not is_dominated:
                pareto_points.append({
                    **data_i,
                    'is_pareto_optimal': True
                })

        # Sort by service level
        pareto_points.sort(key=lambda x: x['achieved_service_level'])

        self.pareto_frontier = pareto_points
        return pareto_points

    def get_summary(self) -> Dict:
        """
        Generate optimization summary statistics.

        Returns:
            Dictionary with summary metrics
        """
        if not self.results:
            self.run_optimization()

        total_current_value = sum(r.current_value for r in self.results)
        total_optimal_value = sum(r.optimal_value for r in self.results)

        # Count changes
        increase_count = sum(1 for r in self.results if r.stock_change > 0)
        decrease_count = sum(1 for r in self.results if r.stock_change < 0)
        no_change_count = sum(1 for r in self.results if r.stock_change == 0)

        # Calculate weighted service levels
        total_weight = sum(r.criticality_weight for r in self.results)

        current_weighted_sl = sum(
            min(0.99, r.current_stock / max(1, r.optimal_stock)) * r.criticality_weight
            for r in self.results
        ) / total_weight if total_weight > 0 else 0.5

        achieved_weighted_sl = sum(
            r.component_service_level * r.criticality_weight
            for r in self.results
        ) / total_weight if total_weight > 0 else self.params.target_service_level

        # Get top changes by absolute value change
        sorted_results = sorted(self.results, key=lambda x: abs(x.value_change), reverse=True)
        top_changes = [
            {
                'component_id': r.component_id,
                'component_name': r.component_name,
                'criticality': r.criticality,
                'stock_change': r.stock_change,
                'value_change': r.value_change
            }
            for r in sorted_results[:10]
        ]

        # Breakdown by criticality
        criticality_breakdown = {}
        for crit in self.CRITICALITY_WEIGHTS.keys():
            crit_results = [r for r in self.results if r.criticality == crit]
            if crit_results:
                criticality_breakdown[crit] = {
                    'count': len(crit_results),
                    'current_value': sum(r.current_value for r in crit_results),
                    'optimal_value': sum(r.optimal_value for r in crit_results),
                    'avg_service_level': np.mean([r.component_service_level for r in crit_results])
                }

        return {
            'parameters': {
                'target_service_level': self.params.target_service_level,
                'holding_cost_rate': self.params.holding_cost_rate,
                'annual_flight_hours': self.params.annual_flight_hours
            },
            'overall_summary': {
                'total_components': len(self.results),
                'current_inventory_value': total_current_value,
                'optimal_inventory_value': total_optimal_value,
                'value_difference': total_optimal_value - total_current_value,
                'current_service_level': current_weighted_sl,
                'achieved_service_level': achieved_weighted_sl,
                'service_level_improvement': achieved_weighted_sl - current_weighted_sl
            },
            'component_counts': {
                'increase_count': increase_count,
                'decrease_count': decrease_count,
                'no_change_count': no_change_count,
                'total_components': len(self.results)
            },
            'top_changes': top_changes,
            'criticality_breakdown': criticality_breakdown
        }

    def get_results_dataframe(self) -> pd.DataFrame:
        """Convert results to pandas DataFrame for export"""
        if not self.results:
            self.run_optimization()

        data = []
        for r in self.results:
            data.append({
                'component_id': r.component_id,
                'component_name': r.component_name,
                'category': r.category,
                'system': r.system,
                'criticality': r.criticality,
                'unit_cost': r.unit_cost,
                'current_stock': r.current_stock,
                'lead_time_days': r.lead_time_days,
                'weibull_shape': r.weibull_shape,
                'weibull_scale': r.weibull_scale,
                'failure_rate': r.failure_rate,
                'expected_demand': r.expected_demand,
                'safety_stock': round(r.safety_stock, 2),
                'reorder_point': round(r.reorder_point, 2),
                'optimal_stock': r.optimal_stock,
                'stock_change': r.stock_change,
                'current_value': r.current_value,
                'optimal_value': r.optimal_value,
                'value_change': r.value_change,
                'service_level': round(r.component_service_level, 4)
            })

        return pd.DataFrame(data)


def run_optimization(csv_path: str, params: dict = None) -> Dict:
    """
    Main entry point for running inventory optimization.

    Args:
        csv_path: Path to component CSV data
        params: Optional dictionary of optimization parameters

    Returns:
        Dictionary with all optimization results
    """
    # Create parameters
    opt_params = OptimizationParameters()
    if params:
        if 'target_service_level' in params:
            opt_params.target_service_level = params['target_service_level']
        if 'holding_cost_rate' in params:
            opt_params.holding_cost_rate = params['holding_cost_rate']
        if 'annual_flight_hours' in params:
            opt_params.annual_flight_hours = params['annual_flight_hours']

    # Create optimizer and run
    optimizer = InventoryOptimizer(opt_params)
    optimizer.load_data(csv_path)
    optimizer.run_optimization()

    # Build curves
    service_level_curve = optimizer.build_service_level_curve()
    pareto_frontier = optimizer.build_pareto_frontier()

    # Get summary and results
    summary = optimizer.get_summary()
    results_df = optimizer.get_results_dataframe()

    return {
        'summary': summary,
        'results': results_df.to_dict(orient='records'),
        'service_level_curve': service_level_curve,
        'pareto_frontier': pareto_frontier
    }


if __name__ == '__main__':
    # Test with sample data
    import sys

    if len(sys.argv) > 1:
        csv_path = sys.argv[1]
    else:
        csv_path = '../IIO.csv'

    results = run_optimization(csv_path)
    print(json.dumps(results['summary'], indent=2))
