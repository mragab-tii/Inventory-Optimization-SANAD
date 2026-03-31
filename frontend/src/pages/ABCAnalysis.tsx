import React, { useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart3,
  Play,
  Loader2,
  Sliders,
  Info,
} from 'lucide-react';
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts';
import { api } from '../services/api';
import type { ABCResult } from '../services/api';
import { DataTable } from '../components/ui/DataTable';
import { AlertBanner } from '../components/ui/AlertBanner';
import { CriticalityBadge } from '../components/ui/Badge';

export const ABCAnalysis: React.FC = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [weights, setWeights] = useState({
    w_criticality: 0.35,
    w_failure_impact: 0.3,
    w_lead_time: 0.2,
    w_variability: 0.15,
  });
  const [results, setResults] = useState<{
    summary: {
      class_a: { count: number; value: number; value_pct: number };
      class_b: { count: number; value: number; value_pct: number };
      class_c: { count: number; value: number; value_pct: number };
      total_value: number;
    };
    weights: Record<string, number>;
    results: ABCResult[];
  } | null>(null);
  const [filter, setFilter] = useState<string>('all');

  const runABCAnalysis = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await api.runABCAnalysis(weights);
      setResults({
        summary: response.summary,
        weights: response.weights,
        results: response.results,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run ABC analysis');
    } finally {
      setIsLoading(false);
    }
  };

  const getClassBadge = (abcClass: string) => {
    switch (abcClass) {
      case 'A':
        return <span className="badge badge-danger font-bold">A</span>;
      case 'B':
        return <span className="badge badge-warning font-bold">B</span>;
      case 'C':
        return <span className="badge badge-success font-bold">C</span>;
      default:
        return <span className="badge">{abcClass}</span>;
    }
  };

  const getRiskBadge = (risk: string) => {
    switch (risk) {
      case 'High':
        return <span className="text-red-600 font-medium">High</span>;
      case 'Medium':
        return <span className="text-amber-600 font-medium">Medium</span>;
      case 'Low':
        return <span className="text-emerald-600 font-medium">Low</span>;
      default:
        return <span>{risk}</span>;
    }
  };

  const filteredData = results?.results.filter((r) => {
    if (filter === 'all') return true;
    return r.abc_class === filter;
  });

  const pieData = results
    ? [
        { name: 'Class A', value: results.summary.class_a.value, count: results.summary.class_a.count },
        { name: 'Class B', value: results.summary.class_b.value, count: results.summary.class_b.count },
        { name: 'Class C', value: results.summary.class_c.value, count: results.summary.class_c.count },
      ]
    : [];

  const COLORS = ['#ef4444', '#f59e0b', '#22c55e'];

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
      render: (value: string, row: ABCResult) => (
        <div>
          <p className="font-medium text-sanad-navy dark:text-white">{value}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">{row.model}</p>
        </div>
      ),
    },
    {
      key: 'abc_class',
      header: 'Class',
      sortable: true,
      render: (value: string) => getClassBadge(value),
    },
    {
      key: 'criticality',
      header: 'Criticality',
      sortable: true,
      render: (value: string) => <CriticalityBadge criticality={value} />,
    },
    {
      key: 'composite_score',
      header: 'Score',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => (
        <span className="font-medium">{(value * 100).toFixed(1)}%</span>
      ),
    },
    {
      key: 'risk_level',
      header: 'Risk',
      sortable: true,
      render: (value: string) => getRiskBadge(value),
    },
    {
      key: 'failure_impact',
      header: 'Failure Impact',
      sortable: true,
      align: 'right' as const,
    },
    {
      key: 'lead_time_days',
      header: 'Lead Time',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => `${value} days`,
    },
    {
      key: 'inventory_value',
      header: 'Value',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => `AED ${value.toLocaleString()}`,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">ABC Analysis</h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">
          Classify inventory by value and importance
        </p>
      </div>

      {/* Controls */}
      <div className="card p-6">
        <div className="flex items-center gap-2 mb-4">
          <Sliders size={18} className="text-sanad-cyan" />
          <h3 className="font-semibold text-sanad-navy dark:text-white">Weight Configuration</h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-6">
          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Criticality Weight
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={weights.w_criticality}
              onChange={(e) =>
                setWeights({ ...weights, w_criticality: parseFloat(e.target.value) })
              }
              className="w-full"
            />
            <p className="text-sm text-center mt-1">{(weights.w_criticality * 100).toFixed(0)}%</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Failure Impact Weight
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={weights.w_failure_impact}
              onChange={(e) =>
                setWeights({ ...weights, w_failure_impact: parseFloat(e.target.value) })
              }
              className="w-full"
            />
            <p className="text-sm text-center mt-1">
              {(weights.w_failure_impact * 100).toFixed(0)}%
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Lead Time Weight
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={weights.w_lead_time}
              onChange={(e) =>
                setWeights({ ...weights, w_lead_time: parseFloat(e.target.value) })
              }
              className="w-full"
            />
            <p className="text-sm text-center mt-1">{(weights.w_lead_time * 100).toFixed(0)}%</p>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
              Variability Weight
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={weights.w_variability}
              onChange={(e) =>
                setWeights({ ...weights, w_variability: parseFloat(e.target.value) })
              }
              className="w-full"
            />
            <p className="text-sm text-center mt-1">{(weights.w_variability * 100).toFixed(0)}%</p>
          </div>

          <div className="flex items-end">
            <button
              onClick={runABCAnalysis}
              disabled={isLoading}
              className="btn-primary w-full flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <Loader2 size={18} className="animate-spin" />
                  Analyzing...
                </>
              ) : (
                <>
                  <Play size={18} />
                  Run Analysis
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Error */}
      {error && <AlertBanner variant="danger" title="Analysis Error" message={error} />}

      {/* Results */}
      {results && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* Summary Cards & Chart */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Class Summary Cards */}
            <div className="space-y-4">
              <button
                onClick={() => setFilter('A')}
                className={`card p-4 w-full text-left transition-all ${
                  filter === 'A' ? 'ring-2 ring-red-500' : ''
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-red-100 dark:bg-red-900/30 flex items-center justify-center">
                      <span className="text-red-600 font-bold">A</span>
                    </div>
                    <div>
                      <p className="font-semibold text-sanad-navy dark:text-white">
                        Class A - Critical Items
                      </p>
                      <p className="text-sm text-slate-500">
                        {results.summary.class_a.count} items ({results.summary.class_a.value_pct.toFixed(1)}% of value)
                      </p>
                    </div>
                  </div>
                  <p className="text-xl font-bold text-red-600">
                    AED {results.summary.class_a.value.toLocaleString()}
                  </p>
                </div>
              </button>

              <button
                onClick={() => setFilter('B')}
                className={`card p-4 w-full text-left transition-all ${
                  filter === 'B' ? 'ring-2 ring-amber-500' : ''
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center">
                      <span className="text-amber-600 font-bold">B</span>
                    </div>
                    <div>
                      <p className="font-semibold text-sanad-navy dark:text-white">
                        Class B - Important Items
                      </p>
                      <p className="text-sm text-slate-500">
                        {results.summary.class_b.count} items ({results.summary.class_b.value_pct.toFixed(1)}% of value)
                      </p>
                    </div>
                  </div>
                  <p className="text-xl font-bold text-amber-600">
                    AED {results.summary.class_b.value.toLocaleString()}
                  </p>
                </div>
              </button>

              <button
                onClick={() => setFilter('C')}
                className={`card p-4 w-full text-left transition-all ${
                  filter === 'C' ? 'ring-2 ring-emerald-500' : ''
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-emerald-100 dark:bg-emerald-900/30 flex items-center justify-center">
                      <span className="text-emerald-600 font-bold">C</span>
                    </div>
                    <div>
                      <p className="font-semibold text-sanad-navy dark:text-white">
                        Class C - Standard Items
                      </p>
                      <p className="text-sm text-slate-500">
                        {results.summary.class_c.count} items ({results.summary.class_c.value_pct.toFixed(1)}% of value)
                      </p>
                    </div>
                  </div>
                  <p className="text-xl font-bold text-emerald-600">
                    AED {results.summary.class_c.value.toLocaleString()}
                  </p>
                </div>
              </button>

              <button
                onClick={() => setFilter('all')}
                className={`text-sm text-sanad-cyan hover:underline ${
                  filter === 'all' ? 'font-bold' : ''
                }`}
              >
                Show All Classes
              </button>
            </div>

            {/* Pie Chart */}
            <div className="card p-4">
              <h3 className="font-semibold text-sanad-navy dark:text-white mb-4">
                Value Distribution
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, percent }) => `${name}: ${((percent ?? 0) * 100).toFixed(0)}%`}
                  >
                    {pieData.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index]} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value) => `AED ${Number(value).toLocaleString()}`}
                  />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Info Box */}
          <div className="card p-4 bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800">
            <div className="flex gap-3">
              <Info size={20} className="text-blue-500 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-blue-700 dark:text-blue-400">
                  ABC Classification Guidelines
                </p>
                <ul className="text-sm text-blue-600 dark:text-blue-300 mt-2 space-y-1">
                  <li>
                    <strong>Class A:</strong> Top 20% by score - Tight control, frequent reviews,
                    accurate records
                  </li>
                  <li>
                    <strong>Class B:</strong> Next 30% - Moderate control, regular reviews
                  </li>
                  <li>
                    <strong>Class C:</strong> Bottom 50% - Simple controls, minimal records
                  </li>
                </ul>
              </div>
            </div>
          </div>

          {/* ABC Table */}
          <DataTable
            data={filteredData || []}
            columns={columns}
            pageSize={15}
            searchPlaceholder="Search ABC analysis..."
            exportFilename="abc_analysis"
          />
        </motion.div>
      )}

      {/* Initial State */}
      {!results && !isLoading && (
        <div className="card p-12 flex flex-col items-center justify-center text-center">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center mb-4">
            <BarChart3 size={32} className="text-white" />
          </div>
          <h2 className="text-xl font-semibold text-sanad-navy dark:text-white mb-2">
            ABC Classification Module
          </h2>
          <p className="text-slate-500 dark:text-slate-400 max-w-md">
            Configure weights and run analysis to classify inventory into A, B, C categories based
            on criticality, failure impact, lead time, and demand variability.
          </p>
        </div>
      )}
    </div>
  );
};
