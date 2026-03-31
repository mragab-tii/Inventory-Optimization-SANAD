/**
 * API Service for SANAD Inventory Optimization Backend
 */

const API_BASE = 'http://localhost:8000';

// =============================================================================
// TYPES
// =============================================================================
export interface DashboardData {
  kpiData: {
    totalParts: number;
    totalInventoryValue: number;
    outOfStock: number;
    lowStock: number;
    criticalParts: number;
    avgLeadTime: number;
  };
  stockStatus: {
    outOfStock: number;
    lowStock: number;
    inStock: number;
    overstock: number;
  };
  criticalityDistribution: Array<{ name: string; value: number }>;
  outOfStockParts: Array<{
    component_id: string;
    part_name: string;
    model: string;
    criticality: string;
    lead_time_days: number;
  }>;
  categoryValue: Record<string, number>;
  leadTimeDistribution: Record<string, number>;
}

export interface ForecastResult {
  component_id: string;
  part_name: string;
  model: string;
  criticality: string;
  current_stock: number;
  avg_monthly_demand: number;
  total_forecast: number;
  forecast_lower: number;
  forecast_upper: number;
  trend: string;
  seasonal: string;
  stock_coverage_months: number;
}

export interface ForecastResponse {
  success: boolean;
  summary: {
    total_forecasted_demand: number;
    parts_increasing: number;
    parts_decreasing: number;
    parts_at_risk: number;
    forecast_months: number;
    confidence_level: number;
  };
  forecasts: ForecastResult[];
  risk_parts: ForecastResult[];
}

export interface ReorderResult {
  component_id: string;
  part_name: string;
  model: string;
  criticality: string;
  current_stock: number;
  reorder_point: number;
  safety_stock: number;
  days_supply: number;
  lead_time_days: number;
  stockout_risk: number;
  action: string;
  urgency: number;
  order_qty: number;
  order_value: number;
}

export interface ReorderResponse {
  success: boolean;
  summary: {
    order_now: number;
    order_soon: number;
    ok: number;
    overstocked: number;
    total_order_value: number;
  };
  recommendations: ReorderResult[];
  critical_urgent: ReorderResult[];
}

export interface ABCResult {
  component_id: string;
  part_name: string;
  model: string;
  category: string;
  criticality: string;
  failure_impact: number;
  lead_time_days: number;
  demand_cv: number;
  composite_score: number;
  unit_cost: number;
  current_stock: number;
  inventory_value: number;
  abc_class: string;
  risk_level: string;
}

export interface ABCResponse {
  success: boolean;
  summary: {
    class_a: { count: number; value: number; value_pct: number };
    class_b: { count: number; value: number; value_pct: number };
    class_c: { count: number; value: number; value_pct: number };
    total_value: number;
  };
  weights: Record<string, number>;
  results: ABCResult[];
}

export interface MLForecastResult {
  component_id: string;
  part_name: string;
  model: string;
  criticality: string;
  current_stock: number;
  avg_monthly_forecast: number;
  total_forecast: number;
  forecast_lower: number;
  forecast_upper: number;
  trend: string;
  seasonal: boolean;
  model_used: string;
  r2_score: number;
  rmse: number;
}

export interface MLForecastResponse {
  success: boolean;
  summary: {
    total_components: number;
    total_forecasted_demand: number;
    avg_forecast_accuracy: number;
    components_increasing: number;
    components_decreasing: number;
    high_demand_alerts: number;
    forecast_months: number;
    method: string;
  };
  forecasts: MLForecastResult[];
  critical_alerts: Array<{
    component_id: string;
    part_name: string;
    criticality: string;
    current_stock: number;
    avg_monthly_forecast: number;
    months_coverage: number;
    trend: string;
    model_used: string;
  }>;
}

export interface OptimizationResult {
  component_id: string;
  part_name: string;
  model: string;
  criticality: string;
  unit_cost: number;
  current_stock: number;
  daily_demand: number;
  safety_stock: number;
  reorder_point: number;
  eoq: number;
  optimal_max_stock: number;
  days_supply: number;
  stockout_risk: number;
  achieved_sl: number;
  target_sl: number;
  holding_cost: number;
  stockout_penalty: number;
  total_cost: number;
  optimal_total_cost: number;
  cost_savings: number;
  action: string;
  order_qty: number;
  lead_time_days: number;
}

export interface OptimizationResponse {
  success: boolean;
  summary: {
    current_inventory_value: number;
    optimal_inventory_value: number;
    value_change: number;
    total_cost_savings: number;
    avg_stockout_risk: number;
    avg_achieved_sl: number;
    order_now_count: number;
    order_soon_count: number;
    ok_count: number;
    overstocked_count: number;
  };
  parameters: {
    service_level_target: number;
    holding_cost_rate: number;
    order_cost: number;
    stockout_penalty_multiplier: number;
    service_levels: Record<string, number>;
  };
  results: OptimizationResult[];
  critical_urgent: OptimizationResult[];
}

export interface AIResponse {
  success: boolean;
  question: string;
  response: string;
}

// =============================================================================
// API FUNCTIONS
// =============================================================================

async function fetchAPI<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || 'API request failed');
  }

  return response.json();
}

export const api = {
  // Health check
  health: () => fetchAPI<{ status: string; data_loaded: boolean; component_count: number }>('/health'),

  // Dashboard
  getDashboard: () => fetchAPI<DashboardData>('/api/dashboard'),

  // Components
  getComponents: () => fetchAPI<{ success: boolean; count: number; components: any[] }>('/api/data'),
  getComponent: (id: string) => fetchAPI<any>(`/api/data/component/${id}`),

  // Forecast
  runForecast: (params: { forecast_months?: number; confidence_level?: number } = {}) =>
    fetchAPI<ForecastResponse>('/api/forecast', {
      method: 'POST',
      body: JSON.stringify({
        forecast_months: params.forecast_months ?? 12,
        confidence_level: params.confidence_level ?? 0.9,
      }),
    }),

  // Reorder
  calculateReorder: () =>
    fetchAPI<ReorderResponse>('/api/reorder', {
      method: 'POST',
      body: JSON.stringify({}),
    }),

  // ABC Analysis
  runABCAnalysis: (
    params: {
      w_criticality?: number;
      w_failure_impact?: number;
      w_lead_time?: number;
      w_variability?: number;
    } = {}
  ) =>
    fetchAPI<ABCResponse>('/api/abc', {
      method: 'POST',
      body: JSON.stringify({
        w_criticality: params.w_criticality ?? 0.35,
        w_failure_impact: params.w_failure_impact ?? 0.3,
        w_lead_time: params.w_lead_time ?? 0.2,
        w_variability: params.w_variability ?? 0.15,
      }),
    }),

  // ML Forecast
  runMLForecast: (params: { forecast_months?: number; method?: string; confidence_level?: number } = {}) =>
    fetchAPI<MLForecastResponse>('/api/ml-forecast', {
      method: 'POST',
      body: JSON.stringify({
        forecast_months: params.forecast_months ?? 12,
        method: params.method ?? 'auto',
        confidence_level: params.confidence_level ?? 0.9,
      }),
    }),

  getMLForecastComponent: (componentId: string) =>
    fetchAPI<{
      historical_dates: string[];
      historical_demand: number[];
      forecast_dates: string[];
      forecasted_demand: number[];
      confidence_lower: number[];
      confidence_upper: number[];
      trend: string;
      seasonality: boolean;
      model: string;
      metrics: { r2: number; rmse: number; mae: number };
    }>(`/api/ml-forecast/component/${componentId}`),

  // Optimization
  runOptimization: (
    params: {
      service_level_target?: number;
      holding_cost_rate?: number;
      order_cost?: number;
      stockout_penalty_multiplier?: number;
      sl_flight_critical?: number;
      sl_mission_critical?: number;
      sl_essential?: number;
      sl_non_essential?: number;
    } = {}
  ) =>
    fetchAPI<OptimizationResponse>('/api/optimization', {
      method: 'POST',
      body: JSON.stringify({
        service_level_target: params.service_level_target ?? 0.95,
        holding_cost_rate: params.holding_cost_rate ?? 0.2,
        order_cost: params.order_cost ?? 100,
        stockout_penalty_multiplier: params.stockout_penalty_multiplier ?? 2.0,
        sl_flight_critical: params.sl_flight_critical ?? 0.99,
        sl_mission_critical: params.sl_mission_critical ?? 0.97,
        sl_essential: params.sl_essential ?? 0.95,
        sl_non_essential: params.sl_non_essential ?? 0.9,
      }),
    }),

  // AI Assistant
  askAI: (question: string) =>
    fetchAPI<AIResponse>('/api/ai', {
      method: 'POST',
      body: JSON.stringify({ question }),
    }),
};

export default api;
