import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Filter,
  X,
  Package,
  DollarSign,
  Clock,
  AlertTriangle,
} from 'lucide-react';
import { useData } from '../context/DataContext';
import { DataTable } from '../components/ui/DataTable';
import { DashboardSkeleton } from '../components/ui/Skeleton';
import { AlertBanner } from '../components/ui/AlertBanner';
import {
  CriticalityBadge,
  StockStatusBadge,
  Badge,
} from '../components/ui/Badge';
import type { Component } from '../types';

export const InventoryBrowser: React.FC = () => {
  const { components, isLoading, error } = useData();
  const [selectedComponent, setSelectedComponent] = useState<Component | null>(null);
  const [filters, setFilters] = useState({
    category: '',
    criticality: '',
    stockStatus: '',
  });
  const [showFilters, setShowFilters] = useState(false);

  // Get unique values for filters
  const categories = useMemo(
    () => [...new Set(components.map((c) => c.category))].sort(),
    [components]
  );

  const criticalities = [
    'Flight Critical',
    'Mission Critical',
    'Essential',
    'Non-Essential',
  ];

  const stockStatuses = ['Out of Stock', 'Low Stock', 'In Stock', 'Overstocked'];

  // Filter components
  const filteredComponents = useMemo(() => {
    return components.filter((c) => {
      if (filters.category && c.category !== filters.category) return false;
      if (filters.criticality && c.criticality !== filters.criticality) return false;
      if (filters.stockStatus) {
        const status =
          c.current_stock === 0
            ? 'Out of Stock'
            : c.current_stock <= c.min_stock_level
            ? 'Low Stock'
            : c.current_stock > c.max_stock_level
            ? 'Overstocked'
            : 'In Stock';
        if (status !== filters.stockStatus) return false;
      }
      return true;
    });
  }, [components, filters]);

  const activeFiltersCount = Object.values(filters).filter(Boolean).length;

  const clearFilters = () => {
    setFilters({ category: '', criticality: '', stockStatus: '' });
  };

  const columns = [
    {
      key: 'component_id',
      header: 'ID',
      sortable: true,
      width: '120px',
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
      render: (value: string, row: Component) => (
        <div>
          <p className="font-medium text-sanad-navy dark:text-white">{value}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">{row.model}</p>
        </div>
      ),
    },
    {
      key: 'category',
      header: 'Category',
      sortable: true,
      render: (value: string) => (
        <Badge variant="default">{value}</Badge>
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
      render: (value: number, row: Component) => (
        <div className="text-right">
          <p className="font-semibold text-sanad-navy dark:text-white">{value}</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Min: {row.min_stock_level}
          </p>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (_: any, row: Component) => (
        <StockStatusBadge
          current={row.current_stock}
          min={row.min_stock_level}
          max={row.max_stock_level}
        />
      ),
    },
    {
      key: 'unit_cost',
      header: 'Unit Cost',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => (
        <span className="font-medium">AED {value.toLocaleString()}</span>
      ),
    },
    {
      key: 'lead_time_days',
      header: 'Lead Time',
      sortable: true,
      align: 'right' as const,
      render: (value: number) => <span>{value} days</span>,
    },
  ];

  if (isLoading) {
    return <DashboardSkeleton />;
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-96">
        <AlertBanner variant="danger" title="Error Loading Data" message={error} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">
            Inventory Browser
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-1">
            Browse and manage your component inventory
          </p>
        </div>

        <button
          onClick={() => setShowFilters(!showFilters)}
          className={`btn-secondary flex items-center gap-2 ${
            activeFiltersCount > 0 ? 'ring-2 ring-sanad-cyan' : ''
          }`}
        >
          <Filter size={16} />
          Filters
          {activeFiltersCount > 0 && (
            <span className="w-5 h-5 rounded-full bg-sanad-cyan text-white text-xs flex items-center justify-center">
              {activeFiltersCount}
            </span>
          )}
        </button>
      </div>

      {/* Filters Panel */}
      <AnimatePresence>
        {showFilters && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="card p-4 overflow-hidden"
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold text-sanad-navy dark:text-white">
                Filter Components
              </h3>
              {activeFiltersCount > 0 && (
                <button
                  onClick={clearFilters}
                  className="text-sm text-sanad-cyan hover:underline flex items-center gap-1"
                >
                  <X size={14} />
                  Clear all
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Category Filter */}
              <div>
                <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
                  Category
                </label>
                <select
                  value={filters.category}
                  onChange={(e) =>
                    setFilters({ ...filters, category: e.target.value })
                  }
                  className="input w-full"
                >
                  <option value="">All Categories</option>
                  {categories.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat}
                    </option>
                  ))}
                </select>
              </div>

              {/* Criticality Filter */}
              <div>
                <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
                  Criticality
                </label>
                <select
                  value={filters.criticality}
                  onChange={(e) =>
                    setFilters({ ...filters, criticality: e.target.value })
                  }
                  className="input w-full"
                >
                  <option value="">All Criticalities</option>
                  {criticalities.map((crit) => (
                    <option key={crit} value={crit}>
                      {crit}
                    </option>
                  ))}
                </select>
              </div>

              {/* Stock Status Filter */}
              <div>
                <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-2">
                  Stock Status
                </label>
                <select
                  value={filters.stockStatus}
                  onChange={(e) =>
                    setFilters({ ...filters, stockStatus: e.target.value })
                  }
                  className="input w-full"
                >
                  <option value="">All Statuses</option>
                  {stockStatuses.map((status) => (
                    <option key={status} value={status}>
                      {status}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Data Table */}
      <DataTable
        data={filteredComponents}
        columns={columns}
        pageSize={15}
        searchPlaceholder="Search by ID, name, model..."
        onRowClick={setSelectedComponent}
        exportFilename="inventory_components"
        emptyMessage="No components found matching your filters"
      />

      {/* Component Detail Drawer */}
      <AnimatePresence>
        {selectedComponent && (
          <>
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/50 z-40"
              onClick={() => setSelectedComponent(null)}
            />

            {/* Drawer */}
            <motion.div
              initial={{ x: '100%' }}
              animate={{ x: 0 }}
              exit={{ x: '100%' }}
              transition={{ type: 'spring', damping: 25, stiffness: 200 }}
              className="fixed right-0 top-0 h-full w-full max-w-lg bg-surface-light dark:bg-surface-dark border-l border-slate-200 dark:border-slate-700/50 z-50 overflow-y-auto"
            >
              <ComponentDetailDrawer
                component={selectedComponent}
                onClose={() => setSelectedComponent(null)}
              />
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
};

// Component Detail Drawer
const ComponentDetailDrawer: React.FC<{
  component: Component;
  onClose: () => void;
}> = ({ component, onClose }) => {
  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-6 border-b border-slate-200 dark:border-slate-700/50">
        <div className="flex items-start justify-between">
          <div>
            <span className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded">
              {component.component_id}
            </span>
            <h2 className="text-xl font-bold text-sanad-navy dark:text-white mt-2">
              {component.part_name}
            </h2>
            <p className="text-slate-500 dark:text-slate-400">{component.model}</p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg"
          >
            <X size={20} />
          </button>
        </div>

        <div className="flex flex-wrap gap-2 mt-4">
          <CriticalityBadge criticality={component.criticality} />
          <Badge variant="default">{component.category}</Badge>
          <StockStatusBadge
            current={component.current_stock}
            min={component.min_stock_level}
            max={component.max_stock_level}
          />
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 p-6 space-y-6">
        {/* Stock Info */}
        <DetailSection title="Stock Information" icon={Package}>
          <DetailRow label="Current Stock" value={component.current_stock} />
          <DetailRow label="Min Stock Level" value={component.min_stock_level} />
          <DetailRow label="Max Stock Level" value={component.max_stock_level} />
          <DetailRow label="Reorder Point" value={component.reorder_point} />
          <DetailRow label="Reorder Quantity" value={component.reorder_quantity} />
        </DetailSection>

        {/* Financial Info */}
        <DetailSection title="Financial" icon={DollarSign}>
          <DetailRow
            label="Unit Cost"
            value={`AED ${component.unit_cost.toLocaleString()}`}
          />
          <DetailRow
            label="Stock Value"
            value={`AED ${(component.unit_cost * component.current_stock).toLocaleString()}`}
          />
        </DetailSection>

        {/* Supply Chain */}
        <DetailSection title="Supply Chain" icon={Clock}>
          <DetailRow label="Lead Time" value={`${component.lead_time_days} days`} />
          <DetailRow label="Supplier ID" value={component.primary_supplier_id} />
          <DetailRow
            label="Shelf Life"
            value={component.shelf_life_months ? `${component.shelf_life_months} months` : 'N/A'}
          />
        </DetailSection>

        {/* Demand Info */}
        <DetailSection title="Demand Analysis" icon={AlertTriangle}>
          <DetailRow
            label="Avg Monthly Demand"
            value={component.avg_monthly_demand.toFixed(2)}
          />
          <DetailRow
            label="Demand CV"
            value={component.demand_cv.toFixed(3)}
          />
          <DetailRow
            label="Demand Trend"
            value={
              component.demand_trend > 0.05
                ? 'Increasing'
                : component.demand_trend < -0.05
                ? 'Decreasing'
                : 'Stable'
            }
          />
          <DetailRow
            label="Variability Class"
            value={component.variability_class}
          />
        </DetailSection>

        {/* Reliability */}
        <DetailSection title="Reliability" icon={AlertTriangle}>
          <DetailRow
            label="MTBF"
            value={`${component.mtbf_hours.toLocaleString()} hours`}
          />
          <DetailRow
            label="Failure Impact Score"
            value={component.failure_impact_score}
          />
          <DetailRow
            label="Weibull Shape (β)"
            value={component.weibull_shape_beta.toFixed(3)}
          />
        </DetailSection>
      </div>

      {/* Footer Actions */}
      <div className="p-6 border-t border-slate-200 dark:border-slate-700/50">
        <div className="flex gap-3">
          <button className="btn-primary flex-1">Create Order</button>
          <button className="btn-secondary flex-1">View History</button>
        </div>
      </div>
    </div>
  );
};

// Helper Components
const DetailSection: React.FC<{
  title: string;
  icon: React.ElementType;
  children: React.ReactNode;
}> = ({ title, icon: Icon, children }) => (
  <div>
    <div className="flex items-center gap-2 mb-3">
      <Icon size={16} className="text-sanad-cyan" />
      <h3 className="font-semibold text-sanad-navy dark:text-white">{title}</h3>
    </div>
    <div className="card p-4 space-y-2">{children}</div>
  </div>
);

const DetailRow: React.FC<{ label: string; value: string | number }> = ({
  label,
  value,
}) => (
  <div className="flex items-center justify-between">
    <span className="text-sm text-slate-500 dark:text-slate-400">{label}</span>
    <span className="text-sm font-medium text-sanad-navy dark:text-white">
      {value}
    </span>
  </div>
);
