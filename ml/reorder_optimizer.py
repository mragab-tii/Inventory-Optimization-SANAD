"""
Reorder Optimization Module

Provides intelligent reorder recommendations based on:
- Forecasted demand
- Supplier reliability
- Lead time variability
- Component criticality
- Service level targets

Calculates:
- Dynamic reorder points
- Optimal order quantities (EOQ-based)
- Safety stock levels
- Expected stockout risk
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from scipy import stats
from datetime import datetime


@dataclass
class ReorderRecommendation:
    """Reorder recommendation for a component"""
    component_id: str
    component_name: str
    criticality: str
    current_stock: int
    reorder_point: int
    reorder_quantity: int
    safety_stock: int
    max_stock_level: int
    days_of_supply: float
    expected_stockout_risk: float
    action_required: str  # 'Order Now', 'Order Soon', 'Monitor', 'Overstocked'
    recommended_order_qty: int
    estimated_order_date: str
    supplier_id: str
    supplier_reliability: float
    effective_lead_time: int
    holding_cost_impact: float
    stockout_cost_impact: float


@dataclass
class ReorderSummary:
    """Summary of all reorder recommendations"""
    total_components: int
    order_now_count: int
    order_soon_count: int
    overstocked_count: int
    total_order_value: float
    avg_days_of_supply: float
    avg_stockout_risk: float
    critical_items_at_risk: List[str]
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class ReorderOptimizer:
    """
    Calculates optimal reorder points and quantities.

    Uses:
    - Forecasted demand from DemandForecaster
    - Supplier reliability data
    - Component criticality
    - Service level targets
    """

    # Service level targets by criticality
    SERVICE_LEVEL_TARGETS = {
        'Flight Critical': 0.99,
        'Mission Critical': 0.97,
        'Essential': 0.95,
        'Non-Essential': 0.90
    }

    # Holding cost rate (annual, as fraction of item value)
    HOLDING_COST_RATE = 0.25

    # Stockout cost multipliers by criticality
    STOCKOUT_COST_MULTIPLIER = {
        'Flight Critical': 50,
        'Mission Critical': 20,
        'Essential': 5,
        'Non-Essential': 1
    }

    def __init__(self):
        self.recommendations: Dict[str, ReorderRecommendation] = {}
        self.summary: Optional[ReorderSummary] = None

    def calculate_safety_stock(
        self,
        avg_demand: float,
        demand_std: float,
        lead_time_days: int,
        lead_time_std: float,
        service_level: float
    ) -> int:
        """
        Calculate safety stock using demand and lead time variability.

        Uses the formula:
        SS = z * sqrt(LT * demand_var + demand_avg^2 * LT_var)

        Args:
            avg_demand: Average daily demand
            demand_std: Standard deviation of daily demand
            lead_time_days: Average lead time
            lead_time_std: Standard deviation of lead time
            service_level: Target service level (0-1)

        Returns:
            Safety stock quantity
        """
        # Z-score for service level
        z = stats.norm.ppf(service_level)

        # Combined standard deviation
        demand_var = demand_std ** 2
        lt_var = lead_time_std ** 2

        combined_std = np.sqrt(
            lead_time_days * demand_var +
            (avg_demand ** 2) * lt_var
        )

        safety_stock = z * combined_std

        return max(1, int(np.ceil(safety_stock)))

    def calculate_reorder_point(
        self,
        avg_daily_demand: float,
        lead_time_days: int,
        safety_stock: int
    ) -> int:
        """
        Calculate reorder point.

        ROP = (Avg Daily Demand × Lead Time) + Safety Stock

        Args:
            avg_daily_demand: Average demand per day
            lead_time_days: Lead time in days
            safety_stock: Safety stock quantity

        Returns:
            Reorder point quantity
        """
        lead_time_demand = avg_daily_demand * lead_time_days
        rop = lead_time_demand + safety_stock

        return max(1, int(np.ceil(rop)))

    def calculate_eoq(
        self,
        annual_demand: float,
        order_cost: float,
        unit_cost: float,
        holding_cost_rate: float = None
    ) -> int:
        """
        Calculate Economic Order Quantity.

        EOQ = sqrt((2 × D × S) / H)

        Args:
            annual_demand: Annual demand quantity
            order_cost: Cost per order (typically $50-200)
            unit_cost: Unit cost of item
            holding_cost_rate: Annual holding cost rate

        Returns:
            Economic order quantity
        """
        if holding_cost_rate is None:
            holding_cost_rate = self.HOLDING_COST_RATE

        holding_cost = unit_cost * holding_cost_rate

        if annual_demand <= 0 or holding_cost <= 0:
            return 1

        eoq = np.sqrt((2 * annual_demand * order_cost) / holding_cost)

        return max(1, int(np.round(eoq)))

    def calculate_stockout_risk(
        self,
        current_stock: int,
        reorder_point: int,
        avg_daily_demand: float,
        demand_std: float,
        lead_time_days: int
    ) -> float:
        """
        Calculate probability of stockout before next order arrives.

        Args:
            current_stock: Current inventory level
            reorder_point: Reorder point
            avg_daily_demand: Average daily demand
            demand_std: Demand standard deviation
            lead_time_days: Lead time

        Returns:
            Stockout probability (0-1)
        """
        if current_stock >= reorder_point * 2:
            return 0.01  # Very low risk if well stocked

        # Days of supply remaining
        if avg_daily_demand > 0:
            days_supply = current_stock / avg_daily_demand
        else:
            return 0.01

        # If we have more days than lead time + buffer, low risk
        if days_supply > lead_time_days * 1.5:
            return 0.05

        # Calculate probability that demand during lead time exceeds current stock
        lt_demand_mean = avg_daily_demand * lead_time_days
        lt_demand_std = demand_std * np.sqrt(lead_time_days)

        if lt_demand_std > 0:
            z = (current_stock - lt_demand_mean) / lt_demand_std
            stockout_prob = 1 - stats.norm.cdf(z)
        else:
            stockout_prob = 0.5 if current_stock < lt_demand_mean else 0.01

        return min(0.99, max(0.01, stockout_prob))

    def get_effective_lead_time(
        self,
        base_lead_time: int,
        lead_time_variability: float,
        supplier_reliability: float
    ) -> Tuple[int, float]:
        """
        Calculate effective lead time accounting for supplier reliability.

        Args:
            base_lead_time: Supplier's stated lead time
            lead_time_variability: CV of lead time
            supplier_reliability: Supplier reliability score (0-1)

        Returns:
            Tuple of (effective_lead_time, lead_time_std)
        """
        # Less reliable suppliers = add buffer to lead time
        reliability_factor = 1 + (1 - supplier_reliability) * 0.3

        effective_lt = int(np.ceil(base_lead_time * reliability_factor))

        # Standard deviation of lead time
        lead_time_std = base_lead_time * lead_time_variability * reliability_factor

        return effective_lt, lead_time_std

    def determine_action(
        self,
        current_stock: int,
        reorder_point: int,
        max_stock: int,
        stockout_risk: float,
        criticality: str
    ) -> str:
        """
        Determine recommended action.

        Args:
            current_stock: Current inventory level
            reorder_point: Reorder point
            max_stock: Maximum stock level
            stockout_risk: Stockout risk probability
            criticality: Component criticality

        Returns:
            Action string
        """
        if current_stock > max_stock * 1.2:
            return 'Overstocked'
        elif current_stock <= reorder_point * 0.5:
            return 'Order Now'
        elif current_stock <= reorder_point:
            return 'Order Soon'
        elif stockout_risk > 0.2 and criticality in ['Flight Critical', 'Mission Critical']:
            return 'Order Soon'
        else:
            return 'Monitor'

    def optimize_component(
        self,
        component: pd.Series,
        supplier: pd.Series,
        forecasted_monthly_demand: float,
        demand_cv: float = 0.5
    ) -> ReorderRecommendation:
        """
        Generate reorder recommendation for a single component.

        Args:
            component: Component data row
            supplier: Supplier data row
            forecasted_monthly_demand: Forecasted average monthly demand
            demand_cv: Coefficient of variation of demand

        Returns:
            ReorderRecommendation object
        """
        comp_id = component['component_id']
        criticality = component['criticality']
        unit_cost = component['unit_cost']
        current_stock = component['current_stock']

        # Get service level target
        service_level = self.SERVICE_LEVEL_TARGETS.get(criticality, 0.95)

        # Calculate demand metrics
        avg_monthly_demand = max(0.1, forecasted_monthly_demand)
        avg_daily_demand = avg_monthly_demand / 30
        demand_std = avg_daily_demand * demand_cv
        annual_demand = avg_monthly_demand * 12

        # Get effective lead time
        base_lead_time = component.get('lead_time_days', supplier['base_lead_time_days'])
        lt_variability = supplier['lead_time_variability']
        reliability = supplier['reliability_score']

        effective_lt, lt_std = self.get_effective_lead_time(
            base_lead_time, lt_variability, reliability
        )

        # Calculate safety stock
        safety_stock = self.calculate_safety_stock(
            avg_daily_demand, demand_std, effective_lt, lt_std, service_level
        )

        # Calculate reorder point
        reorder_point = self.calculate_reorder_point(
            avg_daily_demand, effective_lt, safety_stock
        )

        # Calculate EOQ (assume $100 order cost)
        order_cost = 100
        eoq = self.calculate_eoq(annual_demand, order_cost, unit_cost)

        # Adjust EOQ for criticality (critical items may want smaller, more frequent orders)
        if criticality == 'Flight Critical':
            eoq = max(1, int(eoq * 0.7))
        elif criticality == 'Non-Essential':
            eoq = max(1, int(eoq * 1.3))

        # Calculate max stock level
        max_stock = reorder_point + eoq

        # Days of supply
        days_supply = current_stock / avg_daily_demand if avg_daily_demand > 0 else 999

        # Stockout risk
        stockout_risk = self.calculate_stockout_risk(
            current_stock, reorder_point, avg_daily_demand, demand_std, effective_lt
        )

        # Determine action
        action = self.determine_action(
            current_stock, reorder_point, max_stock, stockout_risk, criticality
        )

        # Recommended order quantity
        if action in ['Order Now', 'Order Soon']:
            recommended_qty = max(eoq, max_stock - current_stock)
        else:
            recommended_qty = 0

        # Estimated order date
        if action == 'Order Now':
            order_date = datetime.now().strftime('%Y-%m-%d')
        elif action == 'Order Soon':
            days_until_rop = (current_stock - reorder_point) / avg_daily_demand if avg_daily_demand > 0 else 30
            order_date = (datetime.now() + pd.Timedelta(days=max(0, days_until_rop))).strftime('%Y-%m-%d')
        else:
            order_date = 'N/A'

        # Cost impacts
        holding_cost = current_stock * unit_cost * self.HOLDING_COST_RATE / 12  # Monthly
        stockout_multiplier = self.STOCKOUT_COST_MULTIPLIER.get(criticality, 1)
        stockout_cost = stockout_risk * unit_cost * stockout_multiplier

        return ReorderRecommendation(
            component_id=comp_id,
            component_name=component.get('component_name', comp_id),
            criticality=criticality,
            current_stock=current_stock,
            reorder_point=reorder_point,
            reorder_quantity=eoq,
            safety_stock=safety_stock,
            max_stock_level=max_stock,
            days_of_supply=round(days_supply, 1),
            expected_stockout_risk=round(stockout_risk, 3),
            action_required=action,
            recommended_order_qty=recommended_qty,
            estimated_order_date=order_date,
            supplier_id=supplier['supplier_id'],
            supplier_reliability=reliability,
            effective_lead_time=effective_lt,
            holding_cost_impact=round(holding_cost, 2),
            stockout_cost_impact=round(stockout_cost, 2)
        )

    def optimize_all(
        self,
        components_df: pd.DataFrame,
        suppliers_df: pd.DataFrame,
        forecasts: Dict[str, float],  # component_id -> avg monthly forecast
        demand_cv_map: Optional[Dict[str, float]] = None,
        progress_callback=None
    ) -> Dict[str, ReorderRecommendation]:
        """
        Generate reorder recommendations for all components.

        Args:
            components_df: Components DataFrame
            suppliers_df: Suppliers DataFrame
            forecasts: Dictionary of component_id -> forecasted monthly demand
            demand_cv_map: Optional dict of component_id -> demand CV
            progress_callback: Optional progress callback

        Returns:
            Dictionary of component_id -> ReorderRecommendation
        """
        results = {}
        total = len(components_df)

        for i, (_, comp) in enumerate(components_df.iterrows()):
            comp_id = comp['component_id']

            # Get supplier
            supplier_id = comp.get('primary_supplier_id', suppliers_df.iloc[0]['supplier_id'])
            supplier = suppliers_df[suppliers_df['supplier_id'] == supplier_id]
            if len(supplier) == 0:
                supplier = suppliers_df.iloc[[0]]
            supplier = supplier.iloc[0]

            # Get forecast
            forecast = forecasts.get(comp_id, comp.get('avg_monthly_demand', 1))

            # Get demand CV
            if demand_cv_map and comp_id in demand_cv_map:
                cv = demand_cv_map[comp_id]
            else:
                cv = comp.get('demand_cv', 0.5)

            results[comp_id] = self.optimize_component(comp, supplier, forecast, cv)

            if progress_callback:
                progress_callback((i + 1) / total)

        self.recommendations = results
        self._generate_summary(components_df)
        return results

    def _generate_summary(self, components_df: pd.DataFrame):
        """Generate summary of recommendations"""
        if not self.recommendations:
            return

        order_now = sum(1 for r in self.recommendations.values() if r.action_required == 'Order Now')
        order_soon = sum(1 for r in self.recommendations.values() if r.action_required == 'Order Soon')
        overstocked = sum(1 for r in self.recommendations.values() if r.action_required == 'Overstocked')

        # Total order value
        total_value = 0
        for comp_id, rec in self.recommendations.items():
            if rec.recommended_order_qty > 0:
                unit_cost = components_df[components_df['component_id'] == comp_id]['unit_cost'].values
                if len(unit_cost) > 0:
                    total_value += rec.recommended_order_qty * unit_cost[0]

        # Average metrics
        days_supply = [r.days_of_supply for r in self.recommendations.values()]
        stockout_risks = [r.expected_stockout_risk for r in self.recommendations.values()]

        # Critical items at risk
        critical_at_risk = [
            r.component_id for r in self.recommendations.values()
            if r.criticality in ['Flight Critical', 'Mission Critical']
            and r.expected_stockout_risk > 0.1
        ]

        self.summary = ReorderSummary(
            total_components=len(self.recommendations),
            order_now_count=order_now,
            order_soon_count=order_soon,
            overstocked_count=overstocked,
            total_order_value=round(total_value, 2),
            avg_days_of_supply=round(np.mean(days_supply), 1),
            avg_stockout_risk=round(np.mean(stockout_risks), 3),
            critical_items_at_risk=critical_at_risk[:10]
        )

    def get_recommendations_dataframe(self) -> pd.DataFrame:
        """Get recommendations as DataFrame"""
        if not self.recommendations:
            return pd.DataFrame()

        rows = []
        for rec in self.recommendations.values():
            rows.append({
                'Component ID': rec.component_id,
                'Component Name': rec.component_name,
                'Criticality': rec.criticality,
                'Current Stock': rec.current_stock,
                'Reorder Point': rec.reorder_point,
                'Safety Stock': rec.safety_stock,
                'Order Quantity': rec.reorder_quantity,
                'Max Stock': rec.max_stock_level,
                'Days of Supply': rec.days_of_supply,
                'Stockout Risk': f"{rec.expected_stockout_risk:.1%}",
                'Action': rec.action_required,
                'Order Qty Recommended': rec.recommended_order_qty,
                'Order Date': rec.estimated_order_date,
                'Supplier': rec.supplier_id,
                'Lead Time': rec.effective_lead_time
            })

        df = pd.DataFrame(rows)

        # Sort by action priority
        action_order = {'Order Now': 0, 'Order Soon': 1, 'Monitor': 2, 'Overstocked': 3}
        df['_sort'] = df['Action'].map(action_order)
        df = df.sort_values(['_sort', 'Stockout Risk'], ascending=[True, False])
        df = df.drop('_sort', axis=1)

        return df.reset_index(drop=True)

    def get_action_summary(self) -> pd.DataFrame:
        """Get summary by action type"""
        if not self.recommendations:
            return pd.DataFrame()

        action_counts = {}
        for rec in self.recommendations.values():
            action = rec.action_required
            if action not in action_counts:
                action_counts[action] = {'count': 0, 'total_value': 0}
            action_counts[action]['count'] += 1
            action_counts[action]['total_value'] += rec.recommended_order_qty * 100  # Approximate

        return pd.DataFrame([
            {'Action': action, 'Count': data['count'], 'Est. Order Value': f"${data['total_value']:,.0f}"}
            for action, data in action_counts.items()
        ])
