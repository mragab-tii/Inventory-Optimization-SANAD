import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Brain,
  Play,
  Loader2,
  Calendar,
  Cpu,
  Target,
  TrendingUp,
  TrendingDown,
  AlertTriangle,
} from 'lucide-react';
import { api } from '../services/api';
import type { MLForecastResult } from '../services/api';
import { DataTable } from '../components/ui/DataTable';
import { AlertBanner } from '../components/ui/AlertBanner';
import { CriticalityBadge } from '../components/ui/Badge';

// Criticality ranking: Flight Critical (1) > Mission Critical (2) > Essential (3) > Non-Essential (4)
const criticalityOrder: Record<string, number> = {
  'Flight Critical': 1,
  'Mission Critical': 2,
  'Essential': 3,
  'Non-Essential': 4,
};

export const MLForecast: React.FC = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [forecastMonths, setForecastMonths] = useState(12);
  const [method, setMethod] = useState('auto');
  const [confidenceLevel, setConfidenceLevel] = useState(0.9);
  const [results, setResults] = useState<{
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
  } | null>(null);

  const runMLForecast = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await api.runMLForecast({
        forecast_months: forecastMonths,
        method,
        confidence_level: confidenceLevel,
      });
      setResults({
        summary: response.summary,
        forecasts: response.forecasts,
        critical_alerts: response.critical_alerts,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run ML forecast');
    } finally {
      setIsLoading(false);
    }
  };

  const columns = [
    {
      key: 'component_id',
      header: 'ID',
      sortable: true,
      width: '100px',
      render: (value: string) => (
        <span className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded">
          {value}
        </span>
      ),
    },
    {
      key: 'part_name',
      header: 'Part Name',
      sortable: true,
      render: (value: string, row: MLForecastResult) => (
        <div>
          <p className="font-medium text-sanad-navy dark:text-white">{value}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">{row.model}</p>
        </div>
      ),
    },
    {
      key: 'criticality',
      header: 'Criticality',
      sortable: true,
      sortFn: (a: MLForecastResult, b: MLForecastResult) => {
        const aOrder = criticalityOrder[a.criticality] ?? 5;
        const bOrder = criticalityOrder[b.criticality] ?? 5;
        return aOrder - bOrder;
      },
      render: (value: string) => <CriticalityBadge criticality={value} />,
    },
    {
      key: 'model_used',
      header: 'Model',
      sortable: true,
      render: (value: string) => (
        <span className="text-xs px-2 py-1 rounded bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400">
          {value.replace('_', ' ')}
        </span>
      ),
    },
    {
      key: 'avg_monthly_forecast',
      header: 'Avg Monthly',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => value.toFixed(2),
    },
    {
      key: 'total_forecast',
      header: 'Total Forecast',
      sortable: true,
      align: 'right' as const,
      render: (value: number, row: MLForecastResult) => (
        <div className="text-right">
          <p className="font-semibold">{value.toFixed(0)}</p>
          <p className="text-xs text-slate-500">
            [{row.forecast_lower.toFixed(0)} - {row.forecast_upper.toFixed(0)}]
          </p>
        </div>
      ),
    },
    {
      key: 'trend',
      header: 'Trend',
      sortable: true,
      render: (value: string) => (
        <div className="flex items-center gap-1">
          {value === 'Increasing' ? (
            <TrendingUp size={14} className="text-red-500" />
          ) : value === 'Decreasing' ? (
            <TrendingDown size={14} className="text-emerald-500" />
          ) : (
            <span className="text-slate-400">—</span>
          )}
          <span>{value}</span>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">ML Forecast</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">
          Machine learning powered demand predictions
        </p>
      </div>

      {/* Controls */}
      <div className="card p-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              <Calendar size={14} className="inline mr-1" />
              Forecast Horizon
            </label>
            <select
              value={forecastMonths}
              onChange={(e) => setForecastMonths(Number(e.target.value))}
              className="input w-full"
            >
              <option value={3}>3 Months</option>
              <option value={6}>6 Months</option>
              <option value={12}>12 Months</option>
              <option value={18}>18 Months</option>
              <option value={24}>24 Months</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              <Cpu size={14} className="inline mr-1" />
              Model Type
            </label>
            <select
              value={method}
              onChange={(e) => setMethod(e.target.value)}
              className="input w-full"
            >
              <option value="auto">Auto (Recommended)</option>
              <option value="moving_average">Moving Average</option>
              <option value="exponential_smoothing">Exponential Smoothing</option>
              <option value="ml">Random Forest</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              <Target size={14} className="inline mr-1" />
              Confidence Level
            </label>
            <select
              value={confidenceLevel}
              onChange={(e) => setConfidenceLevel(Number(e.target.value))}
              className="input w-full"
            >
              <option value={0.8}>80%</option>
              <option value={0.9}>90%</option>
              <option value={0.95}>95%</option>
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={runMLForecast}
              disabled={isLoading}
              className="btn-primary w-full flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <Loader2 size={18} className="animate-spin" />
                  Training Models...
                </>
              ) : (
                <>
                  <Play size={18} />
                  Generate ML Forecast
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Error */}
      {error && <AlertBanner variant="danger" title="ML Forecast Error" message={error} />}

      {/* Results */}
      {results && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <div className="card p-4">
              <p className="text-sm text-slate-500 dark:text-slate-400">Components Analyzed</p>
              <p className="text-2xl font-bold text-sanad-navy dark:text-white">
                {results.summary.total_components}
              </p>
            </div>

            <div className="card p-4">
              <p className="text-sm text-slate-500 dark:text-slate-400">Total Forecast</p>
              <p className="text-2xl font-bold text-sanad-cyan">
                {results.summary.total_forecasted_demand.toLocaleString(undefined, {
                  maximumFractionDigits: 0,
                })}
              </p>
              <p className="text-xs text-slate-400">units</p>
            </div>

            <div className="card p-4">
              <p className="text-sm text-slate-500 dark:text-slate-400">Trending Down</p>
              <p className="text-2xl font-bold text-emerald-600">
                {results.summary.components_decreasing}
              </p>
            </div>

            <div className="card p-4">
              <p className="text-sm text-slate-500 dark:text-slate-400">Trending Up</p>
              <p className="text-2xl font-bold text-red-600">
                {results.summary.components_increasing}
              </p>
            </div>

            <div className="card p-4">
              <p className="text-sm text-slate-500 dark:text-slate-400">High Demand Alerts</p>
              <p className="text-2xl font-bold text-amber-600">
                {results.summary.high_demand_alerts}
              </p>
            </div>
          </div>

          {/* Critical Alerts */}
          {results.critical_alerts.length > 0 && (
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-4">
                <AlertTriangle size={18} className="text-red-500" />
                <h3 className="font-semibold text-sanad-navy dark:text-white">
                  Critical Risk Alerts
                </h3>
              </div>
              <div className="space-y-2">
                {results.critical_alerts.slice(0, 5).map((alert) => (
                  <div
                    key={alert.component_id}
                    className="flex items-center justify-between p-3 bg-red-50 dark:bg-red-900/20 rounded-lg"
                  >
                    <div>
                      <p className="font-medium text-red-700 dark:text-red-400">
                        {alert.part_name}
                      </p>
                      <p className="text-xs text-red-600 dark:text-red-500">
                        {alert.criticality} • Stock: {alert.current_stock} •{' '}
                        {alert.months_coverage.toFixed(1)} months coverage
                      </p>
                    </div>
                    <span className="text-xs px-2 py-1 bg-red-100 dark:bg-red-800 text-red-700 dark:text-red-300 rounded">
                      {alert.trend}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Forecast Table */}
          <DataTable
            data={results.forecasts}
            columns={columns}
            pageSize={15}
            searchPlaceholder="Search ML forecasts..."
            exportFilename="ml_forecast"
          />
        </motion.div>
      )}

      {/* Initial State */}
      {!results && !isLoading && (
        <div className="card p-12 flex flex-col items-center justify-center text-center">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-purple-500 to-purple-600 flex items-center justify-center mb-4">
            <Brain size={32} className="text-white" />
          </div>
          <h2 className="text-xl font-semibold text-sanad-navy dark:text-white mb-2">
            ML Forecasting Module
          </h2>
          <p className="text-slate-500 dark:text-slate-400 max-w-md">
            Train machine learning models on historical demand patterns to generate accurate
            forecasts with confidence intervals.
          </p>
        </div>
      )}
    </div>
  );
};
