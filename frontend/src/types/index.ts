export interface Component {
  component_id: string;
  part_name: string;
  model: string;
  part_number: string;
  category: string;
  system: string;
  criticality: 'Flight Critical' | 'Mission Critical' | 'Essential' | 'Non-Essential';
  criticality_weight: number;
  unit_cost: number;
  weibull_shape_beta: number;
  weibull_scale_eta_hours: number;
  mtbf_hours: number;
  primary_supplier_id: string;
  lead_time_days: number;
  current_stock: number;
  reorder_point: number;
  reorder_quantity: number;
  min_stock_level: number;
  max_stock_level: number;
  failure_impact_score: number;
  shelf_life_months: number;
  is_serialized: boolean;
  is_repairable: boolean;
  total_demand_36m: number;
  avg_monthly_demand: number;
  std_monthly_demand: number;
  demand_cv: number;
  demand_trend: number;
  seasonality_strength: number;
  yoy_growth_rate: number;
  peak_demand_month: number;
  variability_class: string;
  months_with_zero_demand: number;
  max_monthly_demand: number;
  last_12m_demand: number;
  annualized_demand: number;
}

export interface KPIData {
  totalInventoryValue: number;
  totalParts: number;
  outOfStock: number;
  lowStock: number;
  criticalParts: number;
  avgLeadTime: number;
  serviceLevel: number;
}

export interface StockStatus {
  outOfStock: number;
  lowStock: number;
  ok: number;
  overstocked: number;
}

export interface CriticalityDistribution {
  flightCritical: number;
  missionCritical: number;
  essential: number;
  nonEssential: number;
}

export interface ForecastResult {
  componentId: string;
  partName: string;
  criticality: string;
  currentStock: number;
  avgMonthlyForecast: number;
  totalForecast: number;
  trend: 'Increasing' | 'Stable' | 'Decreasing';
  stockCoverage: number;
}

export interface OptimizationResult {
  componentId: string;
  partName: string;
  criticality: string;
  currentStock: number;
  safetyStock: number;
  reorderPoint: number;
  eoq: number;
  optimalMaxStock: number;
  daysSupply: number;
  stockoutRisk: number;
  achievedSL: number;
  totalCost: number;
  optimalTotalCost: number;
  costSavings: number;
  action: 'ORDER NOW' | 'ORDER SOON' | 'OK' | 'OVERSTOCKED';
  orderQty: number;
}

export interface ABCResult {
  componentId: string;
  partName: string;
  criticality: string;
  compositeScore: number;
  abcClass: 'A' | 'B' | 'C';
  riskLevel: 'High' | 'Medium' | 'Low';
}

export type ThemeMode = 'light' | 'dark' | 'system';

export interface AppState {
  components: Component[];
  isLoading: boolean;
  error: string | null;
  theme: ThemeMode;
}
