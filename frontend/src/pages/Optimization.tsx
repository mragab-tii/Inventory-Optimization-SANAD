import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Calculator,
  Play,
  Loader2,
  Settings,
  TrendingUp,
  DollarSign,
  AlertTriangle,
  CheckCircle,
  Info,
} from 'lucide-react';
import { api } from '../services/api';
import type { OptimizationResult } from '../services/api';
import { DataTable } from '../components/ui/DataTable';
import { AlertBanner } from '../components/ui/AlertBanner';
import { CriticalityBadge } from '../components/ui/Badge';

export const Optimization: React.FC = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [params, setParams] = useState({
    service_level_target: 0.95,
    holding_cost_rate: 0.2,
    order_cost: 100,
    stockout_penalty_multiplier: 2.0,
    sl_flight_critical: 0.99,
    sl_mission_critical: 0.97,
    sl_essential: 0.95,
    sl_non_essential: 0.9,
  });
  const [results, setResults] = useState<{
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
    parameters: any;
    results: OptimizationResult[];
    critical_urgent: OptimizationResult[];
  } | null>(null);

  const runOptimization = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await api.runOptimization(params);
      setResults({
        summary: response.summary,
        parameters: response.parameters,
        results: response.results,
        critical_urgent: response.critical_urgent,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run optimization');
    } finally {
      setIsLoading(false);
    }
  };

  const getActionBadge = (action: string) => {
    if (action.includes('OUT OF STOCK')) {
      return <span className="badge badge-danger">OUT OF STOCK</span>;
    }
    if (action === 'ORDER NOW') {
      return <span className="badge badge-danger">ORDER NOW</span>;
    }
    if (action === 'ORDER SOON') {
      return <span className="badge badge-warning">ORDER SOON</span>;
    }
    if (action === 'OVERSTOCKED') {
      return <span className="badge badge-info">OVERSTOCKED</span>;
    }
    return <span className="badge badge-success">OK</span>;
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
      render: (value: string, row: OptimizationResult) => (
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
      render: (value: string) => <CriticalityBadge criticality={value} />,
    },
    {
      key: 'current_stock',
      header: 'Current',
      sortable: true,
      align: 'right' as const,
    },
    {
      key: 'optimal_max_stock',
      header: 'Optimal',
      sortable: true,
      align: 'right' as const,
      render: (value: number, row: OptimizationResult) => (
        <span
          className={
            value > row.current_stock
              ? 'text-red-600 font-medium'
              : value < row.current_stock
              ? 'text-emerald-600 font-medium'
              : ''
          }
        >
          {value}
        </span>
      ),
    },
    {
      key: 'safety_stock',
      header: 'Safety Stock',
      sortable: true,
      align: 'right' as const,
    },
    {
      key: 'reorder_point',
      header: 'ROP',
      sortable: true,
      align: 'right' as const,
    },
    {
      key: 'eoq',
      header: 'EOQ',
      sortable: true,
      align: 'right' as const,
    },
    {
      key: 'achieved_sl',
      header: 'Service Level',
      sortable: true,
      align: 'right' as const,
      render: (value: number, row: OptimizationResult) => (
        <div className="text-right">
          <span
            className={`font-medium ${
              value >= row.target_sl ? 'text-emerald-600' : 'text-amber-600'
            }`}
          >
            {value.toFixed(1)}%
          </span>
          <p className="text-xs text-slate-400">Target: {row.target_sl}%</p>
        </div>
      ),
    },
    {
      key: 'cost_savings',
      header: 'Savings',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => (
        <span className={value > 0 ? 'text-emerald-600 font-medium' : 'text-slate-500'}>
          {value > 0 ? '+' : ''}AED {value.toLocaleString()}
        </span>
      ),
    },
    {
      key: 'action',
      header: 'Action',
      sortable: true,
      render: (value: string) => getActionBadge(value),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">Optimization</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">
          Calculate optimal stock levels and reorder parameters
        </p>
      </div>

      {/* Controls */}
      <div className="card p-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-4">
          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Target Service Level
            </label>
            <select
              value={params.service_level_target}
              onChange={(e) =>
                setParams({ ...params, service_level_target: parseFloat(e.target.value) })
              }
              className="input w-full"
            >
              <option value={0.9}>90%</option>
              <option value={0.95}>95%</option>
              <option value={0.97}>97%</option>
              <option value={0.99}>99%</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Holding Cost Rate
            </label>
            <select
              value={params.holding_cost_rate}
              onChange={(e) =>
                setParams({ ...params, holding_cost_rate: parseFloat(e.target.value) })
              }
              className="input w-full"
            >
              <option value={0.1}>10%</option>
              <option value={0.15}>15%</option>
              <option value={0.2}>20%</option>
              <option value={0.25}>25%</option>
              <option value={0.3}>30%</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Order Cost ($)
            </label>
            <input
              type="number"
              value={params.order_cost}
              onChange={(e) => setParams({ ...params, order_cost: parseFloat(e.target.value) })}
              className="input w-full"
              min={10}
              max={1000}
            />
          </div>

          <div className="flex items-end gap-2">
            <button
              onClick={runOptimization}
              disabled={isLoading}
              className="btn-primary flex-1 flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <Loader2 size={18} className="animate-spin" />
                  Optimizing...
                </>
              ) : (
                <>
                  <Play size={18} />
                  Run Optimization
                </>
              )}
            </button>
            <button
              onClick={() => setShowAdvanced(!showAdvanced)}
              className="btn-secondary p-2"
              title="Advanced Settings"
            >
              <Settings size={18} />
            </button>
          </div>
        </div>

        {/* Advanced Settings */}
        {showAdvanced && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            className="border-t border-slate-200 dark:border-slate-700 pt-4 mt-4"
          >
            <h4 className="font-medium text-sanad-navy dark:text-white mb-4">
              Service Levels by Criticality
            </h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm text-slate-500 mb-1">Flight Critical</label>
                <input
                  type="number"
                  value={params.sl_flight_critical * 100}
                  onChange={(e) =>
                    setParams({ ...params, sl_flight_critical: parseFloat(e.target.value) / 100 })
                  }
                  className="input w-full"
                  min={90}
                  max={100}
                  step={0.5}
                />
              </div>
              <div>
                <label className="block text-sm text-slate-500 mb-1">Mission Critical</label>
                <input
                  type="number"
                  value={params.sl_mission_critical * 100}
                  onChange={(e) =>
                    setParams({ ...params, sl_mission_critical: parseFloat(e.target.value) / 100 })
                  }
                  className="input w-full"
                  min={90}
                  max={100}
                  step={0.5}
                />
              </div>
              <div>
                <label className="block text-sm text-slate-500 mb-1">Essential</label>
                <input
                  type="number"
                  value={params.sl_essential * 100}
                  onChange={(e) =>
                    setParams({ ...params, sl_essential: parseFloat(e.target.value) / 100 })
                  }
                  className="input w-full"
                  min={80}
                  max={100}
                  step={0.5}
                />
              </div>
              <div>
                <label className="block text-sm text-slate-500 mb-1">Non-Essential</label>
                <input
                  type="number"
                  value={params.sl_non_essential * 100}
                  onChange={(e) =>
                    setParams({ ...params, sl_non_essential: parseFloat(e.target.value) / 100 })
                  }
                  className="input w-full"
                  min={80}
                  max={100}
                  step={0.5}
                />
              </div>
            </div>
          </motion.div>
        )}
      </div>

      {/* Equations Reference */}
      <div className="card p-4 bg-slate-50 dark:bg-slate-800/50">
        <div className="flex items-start gap-3">
          <Info size={18} className="text-sanad-cyan flex-shrink-0 mt-0.5" />
          <div className="text-sm">
            <p className="font-medium text-sanad-navy dark:text-white mb-2">
              Optimization Equations Used
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-slate-600 dark:text-slate-400">
              <div>
                <strong>Safety Stock:</strong> SS = Z × σ × √LT
              </div>
              <div>
                <strong>Reorder Point:</strong> ROP = (D × LT) + SS
              </div>
              <div>
                <strong>EOQ:</strong> √(2DS / H)
              </div>
              <div>
                <strong>Stockout Risk:</strong> P(X &gt; Stock) during lead time
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Error */}
      {error && <AlertBanner variant="danger" title="Optimization Error" message={error} />}

      {/* Results */}
      {results && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <DollarSign size={18} className="text-sanad-cyan" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Current Value</p>
              </div>
              <p className="text-2xl font-bold text-sanad-navy dark:text-white">
                AED {results.summary.current_inventory_value.toLocaleString()}
              </p>
            </div>

            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <TrendingUp size={18} className="text-emerald-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Optimal Value</p>
              </div>
              <p className="text-2xl font-bold text-sanad-navy dark:text-white">
                AED {results.summary.optimal_inventory_value.toLocaleString()}
              </p>
              <p
                className={`text-sm ${
                  results.summary.value_change >= 0 ? 'text-red-500' : 'text-emerald-500'
                }`}
              >
                {results.summary.value_change >= 0 ? '+' : ''}AED {results.summary.value_change.toLocaleString()}
              </p>
            </div>

            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <CheckCircle size={18} className="text-emerald-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Avg Service Level</p>
              </div>
              <p className="text-2xl font-bold text-emerald-600">
                {results.summary.avg_achieved_sl.toFixed(1)}%
              </p>
            </div>

            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle size={18} className="text-amber-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Avg Stockout Risk</p>
              </div>
              <p className="text-2xl font-bold text-amber-600">
                {results.summary.avg_stockout_risk.toFixed(1)}%
              </p>
            </div>
          </div>

          {/* Action Summary */}
          <div className="grid grid-cols-4 gap-4">
            <div className="card p-3 text-center">
              <p className="text-2xl font-bold text-red-600">
                {results.summary.order_now_count}
              </p>
              <p className="text-xs text-slate-500">Order Now</p>
            </div>
            <div className="card p-3 text-center">
              <p className="text-2xl font-bold text-amber-600">
                {results.summary.order_soon_count}
              </p>
              <p className="text-xs text-slate-500">Order Soon</p>
            </div>
            <div className="card p-3 text-center">
              <p className="text-2xl font-bold text-emerald-600">{results.summary.ok_count}</p>
              <p className="text-xs text-slate-500">OK</p>
            </div>
            <div className="card p-3 text-center">
              <p className="text-2xl font-bold text-blue-600">
                {results.summary.overstocked_count}
              </p>
              <p className="text-xs text-slate-500">Overstocked</p>
            </div>
          </div>

          {/* Critical Urgent Alert */}
          {results.critical_urgent.length > 0 && (
            <AlertBanner
              variant="danger"
              title={`${results.critical_urgent.length} Critical parts need immediate action`}
              message="Flight-critical and mission-critical parts requiring urgent ordering"
            />
          )}

          {/* Optimization Table */}
          <DataTable
            data={results.results}
            columns={columns}
            pageSize={15}
            searchPlaceholder="Search optimization results..."
            exportFilename="optimization_results"
          />
        </motion.div>
      )}

      {/* Initial State */}
      {!results && !isLoading && (
        <div className="card p-12 flex flex-col items-center justify-center text-center">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-sanad-gold to-accent-600 flex items-center justify-center mb-4">
            <Calculator size={32} className="text-white" />
          </div>
          <h2 className="text-xl font-semibold text-sanad-navy dark:text-white mb-2">
            Inventory Optimization Module
          </h2>
          <p className="text-slate-500 dark:text-slate-400 max-w-md">
            Configure parameters and run optimization to calculate EOQ, safety stock, reorder
            points, and optimal inventory levels.
          </p>
        </div>
      )}
    </div>
  );
};
