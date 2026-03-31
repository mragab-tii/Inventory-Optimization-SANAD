"""
FastAPI Backend for SANAD Inventory Optimization System
Complete implementation matching all Streamlit app functionality
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import pandas as pd
import numpy as np
from scipy import stats
from pathlib import Path
from datetime import datetime, timedelta
import sys

# Add ML module to path
sys.path.insert(0, str(Path(__file__).parent.parent / "ml"))
from demand_forecasting import DemandForecaster

app = FastAPI(
    title="SANAD Inventory Optimization API",
    description="Complete inventory optimization system with forecasting, reorder, ABC analysis, and ML",
    version="2.0.0"
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state for session data
app_state = {
    "data": None,
    "reorder_results": None,
    "abc_results": None,
    "ml_forecast_results": None,
    "optimization_results": None,
}

# =============================================================================
# DATA LOADING
# =============================================================================
def load_components_data() -> pd.DataFrame:
    """Load components data from CSV file"""
    data_path = Path(__file__).parent.parent / "data" / "components.csv"
    if data_path.exists():
        df = pd.read_csv(data_path)
        # Fill NaN values
        df['failure_impact_score'] = df['failure_impact_score'].fillna(5)
        df['avg_monthly_demand'] = df['avg_monthly_demand'].fillna(0)
        df['demand_cv'] = df['demand_cv'].fillna(0.5)
        df['demand_trend'] = df['demand_trend'].fillna(0)
        df['seasonality_strength'] = df['seasonality_strength'].fillna(0)
        return df
    return None


def format_currency(value: float) -> str:
    """Format number as currency"""
    if abs(value) >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    elif abs(value) >= 1_000:
        return f"${value/1_000:.1f}K"
    return f"${value:,.0f}"


def generate_demand_history(df: pd.DataFrame, months: int = 36) -> pd.DataFrame:
    """Generate synthetic monthly demand history from component statistics"""
    records = []
    end_date = datetime.now()

    for _, row in df.iterrows():
        base = row['avg_monthly_demand']
        trend = row['demand_trend']
        seasonality = row['seasonality_strength']
        cv = row['demand_cv'] if row['demand_cv'] > 0 else 0.3
        peak_month = int(row['peak_demand_month']) if pd.notna(row.get('peak_demand_month')) else 6

        for m in range(months):
            date = end_date - timedelta(days=30 * (months - m))
            month_num = date.month

            # Trend adjustment
            demand = base * (1 + trend * m / 12)

            # Seasonality
            phase = 2 * np.pi * (month_num - peak_month) / 12
            demand *= (1 + seasonality * 0.3 * np.sin(phase))

            # Random variation
            if demand > 0:
                demand *= np.random.lognormal(0, cv * 0.5)
            demand = max(0, round(demand))

            records.append({
                'component_id': row['component_id'],
                'year_month': date.strftime('%Y-%m'),
                'demand_quantity': demand
            })

    return pd.DataFrame(records)


# =============================================================================
# PYDANTIC MODELS
# =============================================================================
class ReorderRequest(BaseModel):
    pass  # No parameters needed, uses default service levels


class ABCRequest(BaseModel):
    w_criticality: float = 0.35
    w_failure_impact: float = 0.30
    w_lead_time: float = 0.20
    w_variability: float = 0.15


class MLForecastRequest(BaseModel):
    forecast_months: int = 12
    method: str = "auto"
    confidence_level: float = 0.90


class OptimizationRequest(BaseModel):
    service_level_target: float = 0.95
    holding_cost_rate: float = 0.20
    order_cost: float = 100
    stockout_penalty_multiplier: float = 2.0
    sl_flight_critical: float = 0.99
    sl_mission_critical: float = 0.97
    sl_essential: float = 0.95
    sl_non_essential: float = 0.90


class AIRequest(BaseModel):
    question: str


# =============================================================================
# ENDPOINTS
# =============================================================================
@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": "SANAD Inventory Optimization API",
        "version": "2.0.0",
        "status": "running",
        "endpoints": [
            "/health",
            "/api/data",
            "/api/dashboard",
            "/api/reorder",
            "/api/abc",
            "/api/ml-forecast",
            "/api/optimization",
            "/api/ai"
        ]
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    df = load_components_data()
    return {
        "status": "healthy",
        "data_loaded": df is not None,
        "component_count": len(df) if df is not None else 0
    }


# =============================================================================
# DATA ENDPOINTS
# =============================================================================
@app.get("/api/data")
async def get_data():
    """Get all component data"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    return {
        "success": True,
        "count": len(df),
        "components": df.to_dict(orient='records')
    }


@app.get("/api/data/component/{component_id}")
async def get_component(component_id: str):
    """Get single component details"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    component = df[df['component_id'] == component_id]
    if len(component) == 0:
        raise HTTPException(status_code=404, detail="Component not found")

    return component.iloc[0].to_dict()


# =============================================================================
# DASHBOARD ENDPOINT
# =============================================================================
@app.get("/api/dashboard")
async def get_dashboard():
    """Get dashboard data - matches Streamlit render_dashboard()"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    # Calculate metrics
    total_parts = len(df)
    total_value = (df['unit_cost'] * df['current_stock']).sum()
    out_of_stock = len(df[df['current_stock'] == 0])
    low_stock = len(df[df['current_stock'] <= df['min_stock_level']])
    critical_count = len(df[df['criticality'].isin(['Flight Critical', 'Mission Critical'])])
    avg_lead_time = df['lead_time_days'].mean()

    # Out of stock parts
    oos_parts = df[df['current_stock'] == 0][['component_id', 'part_name', 'model', 'criticality', 'lead_time_days']].to_dict(orient='records')

    # Criticality distribution
    crit_summary = df.groupby('criticality').agg({
        'component_id': 'count',
    }).rename(columns={'component_id': 'count'})
    crit_order = ['Flight Critical', 'Mission Critical', 'Essential', 'Non-Essential']
    criticality_distribution = []
    for crit in crit_order:
        if crit in crit_summary.index:
            criticality_distribution.append({
                'name': crit,
                'value': int(crit_summary.loc[crit, 'count'])
            })

    # Stock status
    stock_status = {
        'outOfStock': int(len(df[df['current_stock'] == 0])),
        'lowStock': int(len(df[(df['current_stock'] > 0) & (df['current_stock'] <= df['min_stock_level'])])),
        'inStock': int(len(df[(df['current_stock'] > df['min_stock_level']) & (df['current_stock'] <= df['max_stock_level'])])),
        'overstock': int(len(df[df['current_stock'] > df['max_stock_level']]))
    }

    # Category value breakdown
    cat_value = df.groupby('category').apply(
        lambda x: (x['unit_cost'] * x['current_stock']).sum()
    ).sort_values(ascending=False).to_dict()

    # Lead time distribution
    lead_time_bins = pd.cut(df['lead_time_days'], bins=[0, 14, 30, 45, 100], labels=['<2 weeks', '2-4 weeks', '4-6 weeks', '>6 weeks'])
    lt_counts = lead_time_bins.value_counts().to_dict()

    return {
        "kpiData": {
            "totalParts": total_parts,
            "totalInventoryValue": float(total_value),
            "outOfStock": out_of_stock,
            "lowStock": low_stock,
            "criticalParts": critical_count,
            "avgLeadTime": float(avg_lead_time)
        },
        "stockStatus": stock_status,
        "criticalityDistribution": criticality_distribution,
        "outOfStockParts": oos_parts,
        "categoryValue": cat_value,
        "leadTimeDistribution": {str(k): int(v) for k, v in lt_counts.items()}
    }


# =============================================================================
# REORDER ENDPOINT
# =============================================================================
@app.post("/api/reorder")
async def calculate_reorder(request: ReorderRequest):
    """Calculate reorder recommendations - matches Streamlit render_reorder()"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    service_levels = {
        'Flight Critical': 0.99,
        'Mission Critical': 0.97,
        'Essential': 0.95,
        'Non-Essential': 0.90
    }

    recommendations = []

    for _, row in df.iterrows():
        current = row['current_stock']
        rop = row['reorder_point']
        roq = row['reorder_quantity']
        lead_time = row['lead_time_days']
        criticality = row['criticality']
        avg_demand = row['avg_monthly_demand']
        daily_demand = avg_demand / 30
        cv = row['demand_cv'] if row['demand_cv'] > 0 else 0.3

        # Calculate days of supply
        days_supply = current / daily_demand if daily_demand > 0 else 999

        # Calculate safety stock based on service level
        service_level = service_levels.get(criticality, 0.95)
        z = stats.norm.ppf(service_level)
        safety_stock = z * cv * daily_demand * np.sqrt(lead_time)

        # Calculate stockout risk
        if daily_demand > 0 and current > 0:
            lt_demand = daily_demand * lead_time
            lt_std = cv * daily_demand * np.sqrt(lead_time)
            if lt_std > 0:
                z_current = (current - lt_demand) / lt_std
                stockout_risk = 1 - stats.norm.cdf(z_current)
            else:
                stockout_risk = 0.01 if current > lt_demand else 0.5
        else:
            stockout_risk = 0.99 if current == 0 and daily_demand > 0 else 0.01

        # Determine action
        if current == 0:
            action = "ORDER NOW - OUT OF STOCK"
            urgency = 1
        elif current <= rop * 0.5:
            action = "ORDER NOW"
            urgency = 2
        elif current <= rop:
            action = "ORDER SOON"
            urgency = 3
        elif current > row['max_stock_level']:
            action = "OVERSTOCKED"
            urgency = 5
        else:
            action = "OK"
            urgency = 4

        # Recommended order quantity
        if action in ["ORDER NOW - OUT OF STOCK", "ORDER NOW", "ORDER SOON"]:
            order_qty = max(roq, int(row['max_stock_level'] - current))
            order_value = order_qty * row['unit_cost']
        else:
            order_qty = 0
            order_value = 0

        recommendations.append({
            'component_id': row['component_id'],
            'part_name': row['part_name'],
            'model': row['model'],
            'criticality': criticality,
            'current_stock': int(current),
            'reorder_point': int(rop),
            'safety_stock': round(safety_stock, 0),
            'days_supply': round(days_supply, 1),
            'lead_time_days': int(lead_time),
            'stockout_risk': round(stockout_risk * 100, 1),
            'action': action,
            'urgency': urgency,
            'order_qty': int(order_qty),
            'order_value': round(order_value, 2)
        })

    rec_df = pd.DataFrame(recommendations).sort_values('urgency')
    app_state['reorder_results'] = rec_df

    # Summary counts
    order_now = len(rec_df[rec_df['action'].str.contains('ORDER NOW')])
    order_soon = len(rec_df[rec_df['action'] == 'ORDER SOON'])
    overstocked = len(rec_df[rec_df['action'] == 'OVERSTOCKED'])
    ok_count = len(rec_df[rec_df['action'] == 'OK'])
    total_order_value = rec_df['order_value'].sum()

    # Critical urgent parts
    critical_urgent = rec_df[
        (rec_df['action'].str.contains('ORDER NOW')) &
        (rec_df['criticality'].isin(['Flight Critical', 'Mission Critical']))
    ].to_dict(orient='records')

    return {
        "success": True,
        "summary": {
            "order_now": order_now,
            "order_soon": order_soon,
            "ok": ok_count,
            "overstocked": overstocked,
            "total_order_value": float(total_order_value)
        },
        "recommendations": rec_df.to_dict(orient='records'),
        "critical_urgent": critical_urgent
    }


# =============================================================================
# ABC ANALYSIS ENDPOINT (Tab 4: ABC Analysis)
# =============================================================================
@app.post("/api/abc")
async def run_abc_analysis(request: ABCRequest):
    """Run ABC analysis - matches Streamlit render_abc()"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    # Normalize weights
    total_w = request.w_criticality + request.w_failure_impact + request.w_lead_time + request.w_variability
    weights = {
        'criticality': request.w_criticality / total_w,
        'failure_impact': request.w_failure_impact / total_w,
        'lead_time': request.w_lead_time / total_w,
        'variability': request.w_variability / total_w
    }

    scores = []

    # Normalize factors
    max_lead = df['lead_time_days'].max()
    max_fail = df['failure_impact_score'].max()
    max_cv = df['demand_cv'].max() if df['demand_cv'].max() > 0 else 1

    for _, row in df.iterrows():
        # Criticality score (1-4 based on level)
        crit_map = {'Flight Critical': 1.0, 'Mission Critical': 0.75, 'Essential': 0.5, 'Non-Essential': 0.25}
        crit_score = crit_map.get(row['criticality'], 0.5)

        # Failure impact (normalized 0-1)
        fail_score = row['failure_impact_score'] / max_fail if max_fail > 0 else 0.5

        # Lead time (normalized, longer = higher score)
        lead_score = row['lead_time_days'] / max_lead if max_lead > 0 else 0.5

        # Variability (normalized)
        var_score = row['demand_cv'] / max_cv if max_cv > 0 else 0.5

        # Weighted composite score
        composite = (
            weights['criticality'] * crit_score +
            weights['failure_impact'] * fail_score +
            weights['lead_time'] * lead_score +
            weights['variability'] * var_score
        )

        scores.append({
            'component_id': row['component_id'],
            'part_name': row['part_name'],
            'model': row['model'],
            'category': row['category'],
            'criticality': row['criticality'],
            'failure_impact': float(row['failure_impact_score']),
            'lead_time_days': int(row['lead_time_days']),
            'demand_cv': round(row['demand_cv'], 3),
            'composite_score': round(composite, 3),
            'unit_cost': float(row['unit_cost']),
            'current_stock': int(row['current_stock']),
            'inventory_value': float(row['unit_cost'] * row['current_stock'])
        })

    score_df = pd.DataFrame(scores).sort_values('composite_score', ascending=False)

    # Assign ABC class (top 20% = A, next 30% = B, rest = C)
    n = len(score_df)
    score_df['abc_class'] = 'C'
    score_df.iloc[:int(n * 0.2), score_df.columns.get_loc('abc_class')] = 'A'
    score_df.iloc[int(n * 0.2):int(n * 0.5), score_df.columns.get_loc('abc_class')] = 'B'

    # Risk level
    score_df['risk_level'] = score_df['composite_score'].apply(
        lambda x: 'High' if x >= 0.7 else ('Medium' if x >= 0.4 else 'Low')
    )

    app_state['abc_results'] = score_df

    # Class summaries
    class_a = score_df[score_df['abc_class'] == 'A']
    class_b = score_df[score_df['abc_class'] == 'B']
    class_c = score_df[score_df['abc_class'] == 'C']

    total_value = score_df['inventory_value'].sum()

    return {
        "success": True,
        "summary": {
            "class_a": {
                "count": len(class_a),
                "value": float(class_a['inventory_value'].sum()),
                "value_pct": float(class_a['inventory_value'].sum() / total_value * 100) if total_value > 0 else 0
            },
            "class_b": {
                "count": len(class_b),
                "value": float(class_b['inventory_value'].sum()),
                "value_pct": float(class_b['inventory_value'].sum() / total_value * 100) if total_value > 0 else 0
            },
            "class_c": {
                "count": len(class_c),
                "value": float(class_c['inventory_value'].sum()),
                "value_pct": float(class_c['inventory_value'].sum() / total_value * 100) if total_value > 0 else 0
            },
            "total_value": float(total_value)
        },
        "weights": weights,
        "results": score_df.to_dict(orient='records')
    }


# =============================================================================
# ML FORECAST ENDPOINT (Tab 5: ML Forecast)
# =============================================================================
@app.post("/api/ml-forecast")
async def run_ml_forecast(request: MLForecastRequest):
    """Run ML-powered forecast - matches Streamlit render_ml_forecasting()"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    # Generate synthetic demand history
    demand_history = generate_demand_history(df, months=36)

    # Initialize and run forecaster
    forecaster = DemandForecaster(forecast_horizon=request.forecast_months)

    forecasts = forecaster.forecast_all(
        demand_history,
        components_df=df,
        method=request.method
    )

    # Get summary
    summary = forecaster.get_summary()

    # Build forecast table
    forecast_rows = []
    for comp_id, forecast in forecasts.items():
        comp_info = df[df['component_id'] == comp_id].iloc[0] if len(df[df['component_id'] == comp_id]) > 0 else None

        total_forecast = sum(forecast.forecasted_demand)
        avg_monthly = total_forecast / len(forecast.forecasted_demand) if forecast.forecasted_demand else 0
        lower_total = sum(forecast.confidence_lower)
        upper_total = sum(forecast.confidence_upper)

        forecast_rows.append({
            'component_id': comp_id,
            'part_name': comp_info['part_name'] if comp_info is not None else 'Unknown',
            'model': comp_info['model'] if comp_info is not None else 'Unknown',
            'criticality': comp_info['criticality'] if comp_info is not None else 'Unknown',
            'current_stock': int(comp_info['current_stock']) if comp_info is not None else 0,
            'avg_monthly_forecast': round(float(avg_monthly), 2),
            'total_forecast': round(float(total_forecast), 1),
            'forecast_lower': round(float(lower_total), 1),
            'forecast_upper': round(float(upper_total), 1),
            'trend': forecast.trend_direction.capitalize(),
            'seasonal': bool(forecast.seasonality_detected),
            'model_used': forecast.model_used,
            'r2_score': float(forecast.metrics.get('r2', 0)),
            'rmse': float(forecast.metrics.get('rmse', 0))
        })

    # Store results
    app_state['ml_forecast_results'] = {
        'forecaster': forecaster,
        'forecasts': forecasts,
        'summary': summary
    }

    # High-risk alerts
    critical_alerts = []
    for comp_id, forecast in forecasts.items():
        comp_info = df[df['component_id'] == comp_id]
        if len(comp_info) == 0:
            continue
        comp_info = comp_info.iloc[0]

        avg_forecast = np.mean(forecast.forecasted_demand) if forecast.forecasted_demand else 0
        current_stock = comp_info['current_stock']
        months_coverage = current_stock / avg_forecast if avg_forecast > 0 else 999

        if (comp_info['criticality'] in ['Flight Critical', 'Mission Critical'] and
            months_coverage < 3 and forecast.trend_direction == 'increasing'):
            critical_alerts.append({
                'component_id': comp_id,
                'part_name': comp_info['part_name'],
                'criticality': comp_info['criticality'],
                'current_stock': int(current_stock),
                'avg_monthly_forecast': round(avg_forecast, 2),
                'months_coverage': round(months_coverage, 1),
                'trend': forecast.trend_direction.capitalize(),
                'model_used': forecast.model_used
            })

    return {
        "success": True,
        "summary": {
            "total_components": summary.total_components,
            "total_forecasted_demand": float(summary.total_forecasted_demand),
            "avg_forecast_accuracy": float(summary.avg_forecast_accuracy),
            "components_increasing": summary.components_with_increasing_trend,
            "components_decreasing": summary.components_with_decreasing_trend,
            "high_demand_alerts": len(summary.high_demand_alerts),
            "forecast_months": request.forecast_months,
            "method": request.method
        },
        "forecasts": forecast_rows,
        "critical_alerts": critical_alerts
    }


@app.get("/api/ml-forecast/component/{component_id}")
async def get_ml_forecast_component(component_id: str):
    """Get ML forecast chart data for a specific component"""
    if app_state['ml_forecast_results'] is None:
        raise HTTPException(status_code=400, detail="No ML forecast results. Run ML forecast first.")

    forecaster = app_state['ml_forecast_results']['forecaster']
    chart_data = forecaster.get_component_forecast_chart_data(component_id)

    if not chart_data:
        raise HTTPException(status_code=404, detail="Component not found in forecast results")

    return chart_data


# =============================================================================
# OPTIMIZATION ENDPOINT (Tab 6: Optimization)
# =============================================================================
@app.post("/api/optimization")
async def run_optimization(request: OptimizationRequest):
    """Run full optimization - matches Streamlit render_optimization()"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    service_levels = {
        'Flight Critical': request.sl_flight_critical,
        'Mission Critical': request.sl_mission_critical,
        'Essential': request.sl_essential,
        'Non-Essential': request.sl_non_essential
    }

    results = []

    for _, row in df.iterrows():
        comp_id = row['component_id']
        criticality = row['criticality']
        unit_cost = row['unit_cost']
        current_stock = row['current_stock']
        lead_time = row['lead_time_days']
        avg_monthly_demand = row['avg_monthly_demand']
        demand_cv = row['demand_cv'] if row['demand_cv'] > 0 else 0.3

        # Get service level for this criticality
        target_sl = service_levels.get(criticality, 0.95)

        # Daily Demand
        daily_demand = avg_monthly_demand / 30
        annual_demand = avg_monthly_demand * 12

        # Demand Standard Deviation
        demand_std = daily_demand * demand_cv

        # Z-Score for Service Level
        z_score = stats.norm.ppf(target_sl)

        # Safety Stock
        safety_stock = z_score * demand_std * np.sqrt(lead_time)
        safety_stock = max(1, int(np.ceil(safety_stock)))

        # Reorder Point
        lead_time_demand = daily_demand * lead_time
        reorder_point = lead_time_demand + safety_stock
        reorder_point = max(1, int(np.ceil(reorder_point)))

        # EOQ
        holding_cost = unit_cost * request.holding_cost_rate
        if annual_demand > 0 and holding_cost > 0:
            eoq = np.sqrt((2 * annual_demand * request.order_cost) / holding_cost)
            eoq = max(1, int(np.round(eoq)))
        else:
            eoq = 1

        # Optimal Max Stock
        optimal_max_stock = reorder_point + eoq

        # Days of Supply
        days_supply = current_stock / daily_demand if daily_demand > 0 else 999

        # Stockout Risk
        lt_demand_mean = daily_demand * lead_time
        lt_demand_std = demand_std * np.sqrt(lead_time)
        if lt_demand_std > 0 and daily_demand > 0:
            z_current = (current_stock - lt_demand_mean) / lt_demand_std
            stockout_risk = 1 - stats.norm.cdf(z_current)
        else:
            stockout_risk = 0.01 if current_stock > lt_demand_mean else 0.5

        # Costs
        avg_inventory = current_stock / 2
        holding_cost_annual = avg_inventory * unit_cost * request.holding_cost_rate
        base_cost = current_stock * unit_cost
        stockout_penalty = stockout_risk * base_cost * request.stockout_penalty_multiplier
        holding_component = base_cost * request.holding_cost_rate
        total_cost = base_cost + holding_component + stockout_penalty

        # Optimal costs
        optimal_base_cost = optimal_max_stock * unit_cost
        optimal_holding = optimal_base_cost * request.holding_cost_rate
        optimal_stockout_risk = 1 - target_sl
        optimal_stockout_penalty = optimal_stockout_risk * optimal_base_cost * request.stockout_penalty_multiplier
        optimal_total_cost = optimal_base_cost + optimal_holding + optimal_stockout_penalty

        # Cost savings
        cost_savings = total_cost - optimal_total_cost

        # Service level
        achieved_service_level = 1 - stockout_risk

        # Determine action
        if current_stock == 0:
            action = "ORDER NOW - OUT OF STOCK"
        elif current_stock <= reorder_point * 0.5:
            action = "ORDER NOW"
        elif current_stock <= reorder_point:
            action = "ORDER SOON"
        elif current_stock > optimal_max_stock * 1.2:
            action = "OVERSTOCKED"
        else:
            action = "OK"

        # Order quantity needed
        if action in ["ORDER NOW - OUT OF STOCK", "ORDER NOW", "ORDER SOON"]:
            order_qty = max(eoq, optimal_max_stock - current_stock)
        else:
            order_qty = 0

        results.append({
            'component_id': comp_id,
            'part_name': row['part_name'],
            'model': row['model'],
            'criticality': criticality,
            'unit_cost': float(unit_cost),
            'current_stock': int(current_stock),
            'daily_demand': round(daily_demand, 3),
            'safety_stock': int(safety_stock),
            'reorder_point': int(reorder_point),
            'eoq': int(eoq),
            'optimal_max_stock': int(optimal_max_stock),
            'days_supply': round(days_supply, 1),
            'stockout_risk': round(stockout_risk * 100, 2),
            'achieved_sl': round(achieved_service_level * 100, 2),
            'target_sl': round(target_sl * 100, 1),
            'holding_cost': round(holding_cost_annual, 2),
            'stockout_penalty': round(stockout_penalty, 2),
            'total_cost': round(total_cost, 2),
            'optimal_total_cost': round(optimal_total_cost, 2),
            'cost_savings': round(cost_savings, 2),
            'action': action,
            'order_qty': int(order_qty),
            'lead_time_days': int(lead_time)
        })

    opt_df = pd.DataFrame(results)
    app_state['optimization_results'] = opt_df

    # Summary metrics
    total_current_value = (opt_df['current_stock'] * opt_df['unit_cost']).sum()
    total_optimal_value = (opt_df['optimal_max_stock'] * opt_df['unit_cost']).sum()
    total_savings = opt_df['cost_savings'].sum()
    avg_stockout_risk = opt_df['stockout_risk'].mean()
    avg_achieved_sl = opt_df['achieved_sl'].mean()

    order_now_count = len(opt_df[opt_df['action'].str.contains('ORDER NOW')])
    order_soon_count = len(opt_df[opt_df['action'] == 'ORDER SOON'])
    overstocked_count = len(opt_df[opt_df['action'] == 'OVERSTOCKED'])
    ok_count = len(opt_df[opt_df['action'] == 'OK'])

    # Critical urgent
    critical_urgent = opt_df[
        (opt_df['action'].str.contains('ORDER NOW')) &
        (opt_df['criticality'].isin(['Flight Critical', 'Mission Critical']))
    ].to_dict(orient='records')

    return {
        "success": True,
        "summary": {
            "current_inventory_value": float(total_current_value),
            "optimal_inventory_value": float(total_optimal_value),
            "value_change": float(total_optimal_value - total_current_value),
            "total_cost_savings": float(total_savings),
            "avg_stockout_risk": float(avg_stockout_risk),
            "avg_achieved_sl": float(avg_achieved_sl),
            "order_now_count": order_now_count,
            "order_soon_count": order_soon_count,
            "ok_count": ok_count,
            "overstocked_count": overstocked_count
        },
        "parameters": {
            "service_level_target": request.service_level_target,
            "holding_cost_rate": request.holding_cost_rate,
            "order_cost": request.order_cost,
            "stockout_penalty_multiplier": request.stockout_penalty_multiplier,
            "service_levels": service_levels
        },
        "results": results,
        "critical_urgent": critical_urgent
    }


# =============================================================================
# AI ASSISTANT ENDPOINT (Tab 7: AI Assistant)
# =============================================================================
@app.post("/api/ai")
async def ai_assistant(request: AIRequest):
    """AI assistant endpoint - matches Streamlit render_ai_assistant()"""
    df = load_components_data()
    if df is None:
        raise HTTPException(status_code=404, detail="No data found")

    question = request.question.lower()

    # Build context
    total_parts = len(df)
    total_value = (df['unit_cost'] * df['current_stock']).sum()
    out_of_stock = df[df['current_stock'] == 0]
    low_stock = df[df['current_stock'] <= df['min_stock_level']]
    crit_counts = df['criticality'].value_counts().to_dict()
    avg_lead = df['lead_time_days'].mean()

    # Simple response logic (can be replaced with actual LLM call)
    response = ""

    if 'total' in question and 'value' in question:
        response = f"The total inventory value is {format_currency(total_value)} across {total_parts} components."

    elif 'out of stock' in question or 'stockout' in question:
        if len(out_of_stock) > 0:
            response = f"There are {len(out_of_stock)} parts out of stock:\n"
            for _, row in out_of_stock.iterrows():
                response += f"- {row['part_name']} {row['model']} ({row['criticality']})\n"
        else:
            response = "All parts are currently in stock."

    elif 'flight critical' in question:
        fc_count = crit_counts.get('Flight Critical', 0)
        response = f"There are {fc_count} flight-critical parts in the inventory."

    elif 'lead time' in question:
        response = f"The average lead time is {avg_lead:.1f} days."

    elif 'order' in question or 'reorder' in question:
        needs_order = df[df['current_stock'] < df['min_stock_level']]
        if len(needs_order) > 0:
            response = f"There are {len(needs_order)} parts that need ordering:\n"
            for _, row in needs_order.iterrows():
                qty = row['min_stock_level'] - row['current_stock']
                response += f"- {row['part_name']} {row['model']}: Order {qty} units ({row['criticality']})\n"
        else:
            response = "All parts are adequately stocked. No immediate orders needed."

    elif 'health' in question or 'summary' in question or 'summarize' in question:
        response = f"""Inventory Health Summary:
- Total Parts: {total_parts}
- Total Value: {format_currency(total_value)}
- Out of Stock: {len(out_of_stock)}
- Low Stock: {len(low_stock)}
- Flight Critical: {crit_counts.get('Flight Critical', 0)}
- Mission Critical: {crit_counts.get('Mission Critical', 0)}
- Average Lead Time: {avg_lead:.1f} days

{'⚠️ ALERT: ' + str(len(out_of_stock)) + ' parts are out of stock!' if len(out_of_stock) > 0 else '✓ All parts are in stock.'}"""

    else:
        response = f"""I can help you with inventory questions. Here's what I know:
- Total Parts: {total_parts}
- Total Value: {format_currency(total_value)}
- Out of Stock: {len(out_of_stock)}
- Low Stock: {len(low_stock)}

Try asking:
- "What is the total inventory value?"
- "Which parts are out of stock?"
- "What parts need ordering?"
- "Summarize the inventory health"
"""

    return {
        "success": True,
        "question": request.question,
        "response": response
    }


# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
