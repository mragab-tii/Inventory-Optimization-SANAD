"""
Criticality-Based Prioritization Module

Implements multi-factor ABC classification using:
- Equipment criticality
- Failure impact on production
- Lead time
- Historical usage variability
- Unit cost / inventory value

Produces:
- Composite criticality score
- ABC classification
- Priority rankings
- Risk assessments
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class CriticalityScore:
    """Criticality assessment for a component"""
    component_id: str
    component_name: str

    # Input factors (normalized 0-1)
    equipment_criticality_score: float
    failure_impact_score: float
    lead_time_score: float
    demand_variability_score: float
    cost_score: float

    # Composite scores
    composite_score: float
    weighted_score: float

    # Classification
    abc_class: str  # A, B, or C
    priority_rank: int
    risk_level: str  # High, Medium, Low

    # Recommendations
    recommended_service_level: float
    safety_stock_multiplier: float
    review_frequency: str  # Daily, Weekly, Monthly


@dataclass
class CriticalitySummary:
    """Summary of criticality analysis"""
    total_components: int
    class_a_count: int
    class_b_count: int
    class_c_count: int
    class_a_value_pct: float
    high_risk_components: List[str]
    avg_composite_score: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class CriticalityScorer:
    """
    Multi-factor criticality scoring and ABC classification.

    Scoring factors:
    1. Equipment Criticality - Impact on flight safety
    2. Failure Impact - Production/mission impact
    3. Lead Time - Procurement difficulty
    4. Demand Variability - Demand unpredictability
    5. Cost - Inventory value impact

    Each factor is normalized 0-1 and weighted.
    """

    # Default weights for each factor
    DEFAULT_WEIGHTS = {
        'equipment_criticality': 0.30,
        'failure_impact': 0.25,
        'lead_time': 0.15,
        'demand_variability': 0.15,
        'cost': 0.15
    }

    # Equipment criticality mapping
    CRITICALITY_SCORES = {
        'Flight Critical': 1.0,
        'Mission Critical': 0.75,
        'Essential': 0.5,
        'Non-Essential': 0.25
    }

    # ABC thresholds (cumulative percentage)
    ABC_THRESHOLDS = {
        'A': 0.80,  # Top 20% of composite score
        'B': 0.50,  # Next 30%
        'C': 0.00   # Bottom 50%
    }

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        """
        Initialize scorer with optional custom weights.

        Args:
            weights: Dictionary of factor weights (must sum to 1.0)
        """
        self.weights = weights or self.DEFAULT_WEIGHTS.copy()

        # Validate weights sum to 1
        weight_sum = sum(self.weights.values())
        if abs(weight_sum - 1.0) > 0.01:
            # Normalize weights
            self.weights = {k: v / weight_sum for k, v in self.weights.items()}

        self.scores: Dict[str, CriticalityScore] = {}
        self.summary: Optional[CriticalitySummary] = None

    def normalize_value(
        self,
        value: float,
        min_val: float,
        max_val: float,
        higher_is_more_critical: bool = True
    ) -> float:
        """
        Normalize a value to 0-1 range.

        Args:
            value: Value to normalize
            min_val: Minimum value in range
            max_val: Maximum value in range
            higher_is_more_critical: If True, higher values = higher criticality

        Returns:
            Normalized value (0-1)
        """
        if max_val == min_val:
            return 0.5

        normalized = (value - min_val) / (max_val - min_val)
        normalized = np.clip(normalized, 0, 1)

        if not higher_is_more_critical:
            normalized = 1 - normalized

        return normalized

    def calculate_equipment_criticality(self, criticality: str) -> float:
        """
        Convert equipment criticality to score.

        Args:
            criticality: Criticality level string

        Returns:
            Score (0-1)
        """
        return self.CRITICALITY_SCORES.get(criticality, 0.5)

    def calculate_failure_impact(
        self,
        failure_impact_score: float,
        criticality: str
    ) -> float:
        """
        Calculate failure impact score.

        Args:
            failure_impact_score: Raw impact score (1-10)
            criticality: Equipment criticality

        Returns:
            Normalized score (0-1)
        """
        # Normalize to 0-1
        base_score = (failure_impact_score - 1) / 9

        # Adjust by criticality
        crit_boost = {'Flight Critical': 0.1, 'Mission Critical': 0.05,
                      'Essential': 0, 'Non-Essential': -0.05}
        adjusted = base_score + crit_boost.get(criticality, 0)

        return np.clip(adjusted, 0, 1)

    def calculate_lead_time_score(
        self,
        lead_time_days: int,
        max_lead_time: int = 90
    ) -> float:
        """
        Calculate lead time criticality score.

        Longer lead times = higher criticality (harder to get)

        Args:
            lead_time_days: Lead time in days
            max_lead_time: Maximum lead time for normalization

        Returns:
            Score (0-1)
        """
        return self.normalize_value(
            lead_time_days, 0, max_lead_time, higher_is_more_critical=True
        )

    def calculate_demand_variability_score(
        self,
        demand_cv: float,
        max_cv: float = 2.0
    ) -> float:
        """
        Calculate demand variability score.

        Higher variability = higher criticality (harder to plan)

        Args:
            demand_cv: Coefficient of variation of demand
            max_cv: Maximum CV for normalization

        Returns:
            Score (0-1)
        """
        return self.normalize_value(
            demand_cv, 0, max_cv, higher_is_more_critical=True
        )

    def calculate_cost_score(
        self,
        unit_cost: float,
        annual_demand: float,
        max_annual_value: float = 500000
    ) -> float:
        """
        Calculate cost/value score.

        Higher value items = higher criticality (more impact on inventory value)

        Args:
            unit_cost: Unit cost
            annual_demand: Annual demand quantity
            max_annual_value: Maximum annual value for normalization

        Returns:
            Score (0-1)
        """
        annual_value = unit_cost * annual_demand
        return self.normalize_value(
            annual_value, 0, max_annual_value, higher_is_more_critical=True
        )

    def determine_abc_class(self, percentile_rank: float) -> str:
        """
        Determine ABC class based on percentile rank.

        Args:
            percentile_rank: Percentile rank (0-1, higher = more critical)

        Returns:
            ABC class ('A', 'B', or 'C')
        """
        if percentile_rank >= self.ABC_THRESHOLDS['A']:
            return 'A'
        elif percentile_rank >= self.ABC_THRESHOLDS['B']:
            return 'B'
        else:
            return 'C'

    def determine_risk_level(self, composite_score: float, abc_class: str) -> str:
        """
        Determine risk level.

        Args:
            composite_score: Composite criticality score
            abc_class: ABC classification

        Returns:
            Risk level string
        """
        if abc_class == 'A' or composite_score > 0.7:
            return 'High'
        elif abc_class == 'B' or composite_score > 0.4:
            return 'Medium'
        else:
            return 'Low'

    def get_recommendations(
        self,
        abc_class: str,
        risk_level: str,
        criticality: str
    ) -> Tuple[float, float, str]:
        """
        Get recommendations based on classification.

        Args:
            abc_class: ABC class
            risk_level: Risk level
            criticality: Equipment criticality

        Returns:
            Tuple of (service_level, safety_stock_multiplier, review_frequency)
        """
        # Service level targets
        if criticality == 'Flight Critical':
            service_level = 0.99
        elif abc_class == 'A':
            service_level = 0.98
        elif abc_class == 'B':
            service_level = 0.95
        else:
            service_level = 0.90

        # Safety stock multiplier
        if risk_level == 'High':
            ss_multiplier = 1.5
        elif risk_level == 'Medium':
            ss_multiplier = 1.2
        else:
            ss_multiplier = 1.0

        # Review frequency
        if abc_class == 'A' or criticality == 'Flight Critical':
            review_freq = 'Daily'
        elif abc_class == 'B':
            review_freq = 'Weekly'
        else:
            review_freq = 'Monthly'

        return service_level, ss_multiplier, review_freq

    def score_component(
        self,
        component: pd.Series,
        max_values: Dict[str, float]
    ) -> CriticalityScore:
        """
        Calculate criticality score for a single component.

        Args:
            component: Component data row
            max_values: Dictionary of max values for normalization

        Returns:
            CriticalityScore object
        """
        comp_id = component['component_id']
        comp_name = component.get('component_name', comp_id)
        criticality = component['criticality']

        # Calculate individual factor scores
        equip_crit_score = self.calculate_equipment_criticality(criticality)

        failure_impact = component.get('failure_impact_score', 5)
        failure_score = self.calculate_failure_impact(failure_impact, criticality)

        lead_time = component.get('lead_time_days', 30)
        lead_time_score = self.calculate_lead_time_score(
            lead_time, max_values.get('lead_time', 90)
        )

        demand_cv = component.get('demand_cv', 0.5)
        variability_score = self.calculate_demand_variability_score(
            demand_cv, max_values.get('demand_cv', 2.0)
        )

        unit_cost = component.get('unit_cost', 1000)
        annual_demand = component.get('annualized_demand',
                                      component.get('total_demand_36m', 12) / 3)
        cost_score = self.calculate_cost_score(
            unit_cost, annual_demand, max_values.get('annual_value', 500000)
        )

        # Calculate composite score (unweighted average)
        factor_scores = [equip_crit_score, failure_score, lead_time_score,
                        variability_score, cost_score]
        composite_score = np.mean(factor_scores)

        # Calculate weighted score
        weighted_score = (
            self.weights['equipment_criticality'] * equip_crit_score +
            self.weights['failure_impact'] * failure_score +
            self.weights['lead_time'] * lead_time_score +
            self.weights['demand_variability'] * variability_score +
            self.weights['cost'] * cost_score
        )

        return CriticalityScore(
            component_id=comp_id,
            component_name=comp_name,
            equipment_criticality_score=round(equip_crit_score, 3),
            failure_impact_score=round(failure_score, 3),
            lead_time_score=round(lead_time_score, 3),
            demand_variability_score=round(variability_score, 3),
            cost_score=round(cost_score, 3),
            composite_score=round(composite_score, 3),
            weighted_score=round(weighted_score, 3),
            abc_class='',  # Set after ranking
            priority_rank=0,  # Set after ranking
            risk_level='',  # Set after ranking
            recommended_service_level=0,
            safety_stock_multiplier=0,
            review_frequency=''
        )

    def score_all(
        self,
        components_df: pd.DataFrame,
        progress_callback=None
    ) -> Dict[str, CriticalityScore]:
        """
        Score all components and assign ABC classifications.

        Args:
            components_df: Components DataFrame
            progress_callback: Optional progress callback

        Returns:
            Dictionary of component_id -> CriticalityScore
        """
        # Calculate max values for normalization
        max_values = {
            'lead_time': components_df['lead_time_days'].max() if 'lead_time_days' in components_df.columns else 90,
            'demand_cv': components_df['demand_cv'].max() if 'demand_cv' in components_df.columns else 2.0,
            'annual_value': (components_df['unit_cost'] *
                           components_df.get('annualized_demand',
                                            components_df.get('total_demand_36m', 12) / 3)).max()
        }

        # Score each component
        scores = {}
        total = len(components_df)

        for i, (_, comp) in enumerate(components_df.iterrows()):
            scores[comp['component_id']] = self.score_component(comp, max_values)

            if progress_callback:
                progress_callback((i + 1) / total * 0.5)  # First 50% of progress

        # Rank by weighted score
        sorted_ids = sorted(
            scores.keys(),
            key=lambda x: scores[x].weighted_score,
            reverse=True
        )

        # Assign rankings and ABC classes
        n = len(sorted_ids)
        for rank, comp_id in enumerate(sorted_ids, 1):
            score = scores[comp_id]
            percentile = 1 - (rank / n)  # Higher rank = higher percentile

            score.priority_rank = rank
            score.abc_class = self.determine_abc_class(percentile)
            score.risk_level = self.determine_risk_level(
                score.weighted_score, score.abc_class
            )

            # Get recommendations
            criticality = components_df[
                components_df['component_id'] == comp_id
            ]['criticality'].values[0]

            sl, ss_mult, review = self.get_recommendations(
                score.abc_class, score.risk_level, criticality
            )
            score.recommended_service_level = sl
            score.safety_stock_multiplier = ss_mult
            score.review_frequency = review

            if progress_callback:
                progress_callback(0.5 + (rank / n) * 0.5)  # Second 50% of progress

        self.scores = scores
        self._generate_summary(components_df)

        return scores

    def _generate_summary(self, components_df: pd.DataFrame):
        """Generate summary of criticality analysis"""
        if not self.scores:
            return

        class_counts = {'A': 0, 'B': 0, 'C': 0}
        class_values = {'A': 0, 'B': 0, 'C': 0}
        high_risk = []

        for comp_id, score in self.scores.items():
            class_counts[score.abc_class] += 1

            # Get component value
            comp = components_df[components_df['component_id'] == comp_id]
            if len(comp) > 0:
                value = comp['unit_cost'].values[0] * comp.get('current_stock', pd.Series([1])).values[0]
                class_values[score.abc_class] += value

            if score.risk_level == 'High':
                high_risk.append(comp_id)

        total_value = sum(class_values.values())
        class_a_value_pct = class_values['A'] / total_value if total_value > 0 else 0

        self.summary = CriticalitySummary(
            total_components=len(self.scores),
            class_a_count=class_counts['A'],
            class_b_count=class_counts['B'],
            class_c_count=class_counts['C'],
            class_a_value_pct=round(class_a_value_pct, 3),
            high_risk_components=high_risk[:10],
            avg_composite_score=round(
                np.mean([s.composite_score for s in self.scores.values()]), 3
            )
        )

    def get_scores_dataframe(self) -> pd.DataFrame:
        """Get scores as DataFrame"""
        if not self.scores:
            return pd.DataFrame()

        rows = []
        for score in self.scores.values():
            rows.append({
                'Component ID': score.component_id,
                'Component Name': score.component_name,
                'ABC Class': score.abc_class,
                'Priority Rank': score.priority_rank,
                'Risk Level': score.risk_level,
                'Composite Score': score.composite_score,
                'Weighted Score': score.weighted_score,
                'Equipment Criticality': score.equipment_criticality_score,
                'Failure Impact': score.failure_impact_score,
                'Lead Time Score': score.lead_time_score,
                'Demand Variability': score.demand_variability_score,
                'Cost Score': score.cost_score,
                'Target Service Level': f"{score.recommended_service_level:.0%}",
                'Safety Stock Multiplier': score.safety_stock_multiplier,
                'Review Frequency': score.review_frequency
            })

        df = pd.DataFrame(rows)
        return df.sort_values('Priority Rank').reset_index(drop=True)

    def get_abc_distribution(self) -> pd.DataFrame:
        """Get ABC class distribution summary"""
        if not self.summary:
            return pd.DataFrame()

        return pd.DataFrame([
            {'Class': 'A', 'Count': self.summary.class_a_count,
             'Description': 'High criticality - tight control'},
            {'Class': 'B', 'Count': self.summary.class_b_count,
             'Description': 'Medium criticality - moderate control'},
            {'Class': 'C', 'Count': self.summary.class_c_count,
             'Description': 'Low criticality - basic control'}
        ])

    def get_factor_analysis(self) -> pd.DataFrame:
        """Get analysis of scoring factors"""
        if not self.scores:
            return pd.DataFrame()

        factors = ['equipment_criticality_score', 'failure_impact_score',
                   'lead_time_score', 'demand_variability_score', 'cost_score']

        analysis = []
        for factor in factors:
            values = [getattr(s, factor) for s in self.scores.values()]
            analysis.append({
                'Factor': factor.replace('_score', '').replace('_', ' ').title(),
                'Weight': self.weights.get(factor.replace('_score', ''), 0),
                'Mean': round(np.mean(values), 3),
                'Std': round(np.std(values), 3),
                'Min': round(np.min(values), 3),
                'Max': round(np.max(values), 3)
            })

        return pd.DataFrame(analysis)
