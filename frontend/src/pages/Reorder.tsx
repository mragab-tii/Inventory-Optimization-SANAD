import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  CheckCircle,
  Clock,
  Package,
  Loader2,
  RefreshCw,
  DollarSign,
} from 'lucide-react';
import { api } from '../services/api';
import type { ReorderResult } from '../services/api';
import { DataTable } from '../components/ui/DataTable';
import { AlertBanner } from '../components/ui/AlertBanner';
import { CriticalityBadge } from '../components/ui/Badge';

export const Reorder: React.FC = () => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<{
    summary: {
      order_now: number;
      order_soon: number;
      ok: number;
      overstocked: number;
      total_order_value: number;
    };
    recommendations: ReorderResult[];
    critical_urgent: ReorderResult[];
  } | null>(null);
  const [filter, setFilter] = useState<string>('all');

  const loadReorderData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await api.calculateReorder();
      setResults({
        summary: response.summary,
        recommendations: response.recommendations,
        critical_urgent: response.critical_urgent,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to calculate reorder');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadReorderData();
  }, []);

  const getActionBadge = (action: string) => {
    if (action.includes('OUT OF STOCK')) {
      return (
        <span className="badge badge-danger flex items-center gap-1">
          <AlertTriangle size={12} />
          OUT OF STOCK
        </span>
      );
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

  const filteredData = results?.recommendations.filter((r) => {
    if (filter === 'all') return true;
    if (filter === 'order_now') return r.action.includes('ORDER NOW');
    if (filter === 'order_soon') return r.action === 'ORDER SOON';
    if (filter === 'ok') return r.action === 'OK';
    if (filter === 'overstocked') return r.action === 'OVERSTOCKED';
    return true;
  });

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
      render: (value: string, row: ReorderResult) => (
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
      header: 'Stock',
      sortable: true,
      align: 'right' as const,
      render: (value: number, row: ReorderResult) => (
        <div className="text-right">
          <p className="font-semibold">{value}</p>
          <p className="text-xs text-slate-500">ROP: {row.reorder_point}</p>
        </div>
      ),
    },
    {
      key: 'days_supply',
      header: 'Days Supply',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => (
        <span
          className={`font-medium ${
            value < 14 ? 'text-red-600' : value < 30 ? 'text-amber-600' : 'text-emerald-600'
          }`}
        >
          {value > 100 ? '99+' : value.toFixed(0)} days
        </span>
      ),
    },
    {
      key: 'stockout_risk',
      header: 'Stockout Risk',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => (
        <span
          className={`font-medium ${
            value > 50 ? 'text-red-600' : value > 20 ? 'text-amber-600' : 'text-emerald-600'
          }`}
        >
          {value.toFixed(1)}%
        </span>
      ),
    },
    {
      key: 'action',
      header: 'Action',
      sortable: true,
      render: (value: string) => getActionBadge(value),
    },
    {
      key: 'order_qty',
      header: 'Order Qty',
      sortable: true,
      align: 'right' as const,
      render: (value: number) =>
        value > 0 ? (
          <span className="font-semibold text-sanad-cyan">{value}</span>
        ) : (
          <span className="text-slate-400">—</span>
        ),
    },
    {
      key: 'order_value',
      header: 'Order Value',
      sortable: true,
      align: 'right' as const,
      render: (value: number) =>
        value > 0 ? (
          <span className="font-medium">AED {value.toLocaleString()}</span>
        ) : (
          <span className="text-slate-400">—</span>
        ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">
            Reorder Management
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Manage reorder points and generate purchase orders
          </p>
        </div>
        <button
          onClick={loadReorderData}
          disabled={isLoading}
          className="btn-secondary flex items-center gap-2"
        >
          <RefreshCw size={16} className={isLoading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {/* Error */}
      {error && <AlertBanner variant="danger" title="Error" message={error} />}

      {/* Loading */}
      {isLoading && !results && (
        <div className="card p-12 flex flex-col items-center justify-center">
          <Loader2 size={48} className="animate-spin text-sanad-cyan mb-4" />
          <p className="text-slate-500">Calculating reorder recommendations...</p>
        </div>
      )}

      {/* Results */}
      {results && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="space-y-6"
        >
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            <button
              onClick={() => setFilter('order_now')}
              className={`card p-4 text-left transition-all ${
                filter === 'order_now' ? 'ring-2 ring-red-500' : ''
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                <AlertTriangle size={18} className="text-red-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Order Now</p>
              </div>
              <p className="text-2xl font-bold text-red-600">{results.summary.order_now}</p>
            </button>

            <button
              onClick={() => setFilter('order_soon')}
              className={`card p-4 text-left transition-all ${
                filter === 'order_soon' ? 'ring-2 ring-amber-500' : ''
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                <Clock size={18} className="text-amber-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Order Soon</p>
              </div>
              <p className="text-2xl font-bold text-amber-600">{results.summary.order_soon}</p>
            </button>

            <button
              onClick={() => setFilter('ok')}
              className={`card p-4 text-left transition-all ${
                filter === 'ok' ? 'ring-2 ring-emerald-500' : ''
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                <CheckCircle size={18} className="text-emerald-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">OK</p>
              </div>
              <p className="text-2xl font-bold text-emerald-600">{results.summary.ok}</p>
            </button>

            <button
              onClick={() => setFilter('overstocked')}
              className={`card p-4 text-left transition-all ${
                filter === 'overstocked' ? 'ring-2 ring-blue-500' : ''
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                <Package size={18} className="text-blue-500" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Overstocked</p>
              </div>
              <p className="text-2xl font-bold text-blue-600">{results.summary.overstocked}</p>
            </button>

            <button
              onClick={() => setFilter('all')}
              className={`card p-4 text-left transition-all ${
                filter === 'all' ? 'ring-2 ring-sanad-cyan' : ''
              }`}
            >
              <div className="flex items-center gap-2 mb-2">
                <DollarSign size={18} className="text-sanad-cyan" />
                <p className="text-sm text-slate-500 dark:text-slate-400">Total Order Value</p>
              </div>
              <p className="text-2xl font-bold text-sanad-cyan">
                AED {results.summary.total_order_value.toLocaleString()}
              </p>
            </button>
          </div>

          {/* Critical Urgent Alert */}
          {results.critical_urgent.length > 0 && (
            <AlertBanner
              variant="danger"
              title={`${results.critical_urgent.length} Critical/Mission-Critical parts need immediate ordering`}
              message="These flight-critical and mission-critical parts are out of stock or critically low"
            />
          )}

          {/* Filter indicator */}
          {filter !== 'all' && (
            <div className="flex items-center gap-2">
              <span className="text-sm text-slate-500">
                Showing: <strong>{filter.replace('_', ' ').toUpperCase()}</strong>
              </span>
              <button
                onClick={() => setFilter('all')}
                className="text-sm text-sanad-cyan hover:underline"
              >
                Clear filter
              </button>
            </div>
          )}

          {/* Reorder Table */}
          <DataTable
            data={filteredData || []}
            columns={columns}
            pageSize={15}
            searchPlaceholder="Search reorder items..."
            exportFilename="reorder_recommendations"
          />
        </motion.div>
      )}
    </div>
  );
};
