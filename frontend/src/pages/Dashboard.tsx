import React from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  TrendingDown,
  Clock,
  Shield,
  ArrowRight,
  Package,
} from 'lucide-react';
import { DirhamIcon } from '../components/icons/DirhamIcon';
import { useData } from '../context/DataContext';
import { KPICard } from '../components/ui/KPICard';
import { AlertBanner } from '../components/ui/AlertBanner';
import { DashboardSkeleton } from '../components/ui/Skeleton';
import { CriticalityDonut } from '../components/charts/CriticalityDonut';
import { StockStatusBar } from '../components/charts/StockStatusBar';

const formatCurrency = (value: number): string => {
  if (value >= 1_000_000) {
    return `AED ${(value / 1_000_000).toFixed(2)}M`;
  } else if (value >= 1_000) {
    return `AED ${(value / 1_000).toFixed(1)}K`;
  }
  return `AED ${value.toFixed(0)}`;
};

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

export const Dashboard: React.FC = () => {
  const {
    isLoading,
    error,
    kpiData,
    stockStatus,
    criticalityDistribution,
    components,
  } = useData();

  if (isLoading) {
    return <DashboardSkeleton />;
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-96">
        <AlertBanner
          variant="danger"
          title="Error Loading Data"
          message={error}
        />
      </div>
    );
  }

  const outOfStockParts = components.filter((c) => c.current_stock === 0);

  return (
    <motion.div
      variants={containerVariants}
      initial="hidden"
      animate="visible"
      className="space-y-6"
    >
      {/* Page Header */}
      <motion.div variants={itemVariants}>
        <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">
          Inventory Dashboard
        </h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">
          Real-time overview of your aerospace inventory
        </p>
      </motion.div>

      {/* KPI Cards */}
      <motion.div
        variants={itemVariants}
        className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4"
      >
        <KPICard
          title="Total Inventory Value"
          value={formatCurrency(kpiData.totalInventoryValue)}
          icon={DirhamIcon}
          accentColor="cyan"
        />

        <KPICard
          title="Total Parts"
          value={kpiData.totalParts}
          icon={Package}
          accentColor="cyan"
        />

        <KPICard
          title="Out of Stock"
          value={kpiData.outOfStock}
          subtitle="Immediate attention needed"
          icon={AlertTriangle}
          accentColor={kpiData.outOfStock > 0 ? 'red' : 'emerald'}
        />

        <KPICard
          title="Low Stock"
          value={kpiData.lowStock}
          subtitle="At or below minimum level"
          icon={TrendingDown}
          accentColor={kpiData.lowStock > 5 ? 'amber' : 'emerald'}
        />

        <KPICard
          title="Critical Parts"
          value={kpiData.criticalParts}
          subtitle="Flight & Mission Critical"
          icon={Shield}
          accentColor="gold"
        />

        <KPICard
          title="Avg Lead Time"
          value={`${kpiData.avgLeadTime.toFixed(0)} days`}
          subtitle="Average supplier lead time"
          icon={Clock}
          accentColor="cyan"
        />
      </motion.div>

      {/* Alerts Section */}
      <motion.div variants={itemVariants} className="space-y-3">
        {kpiData.outOfStock > 0 && (
          <AlertBanner
            variant="danger"
            title={`CRITICAL: ${kpiData.outOfStock} parts are OUT OF STOCK`}
            message={`${outOfStockParts
              .slice(0, 3)
              .map((p) => p.part_name)
              .join(', ')}${
              outOfStockParts.length > 3
                ? ` and ${outOfStockParts.length - 3} more...`
                : ''
            }`}
            action={{
              label: 'View all out of stock items',
              onClick: () => {},
            }}
          />
        )}

        {kpiData.lowStock > 0 && (
          <AlertBanner
            variant="warning"
            title={`WARNING: ${kpiData.lowStock} parts at or below minimum stock level`}
            message="Review these items to prevent stockouts"
            action={{
              label: 'View low stock items',
              onClick: () => {},
            }}
          />
        )}

        {kpiData.outOfStock === 0 && kpiData.lowStock === 0 && (
          <AlertBanner
            variant="success"
            title="All parts are adequately stocked"
            message="No immediate stock concerns detected"
          />
        )}
      </motion.div>

      {/* Charts Section */}
      <motion.div
        variants={itemVariants}
        className="grid grid-cols-1 lg:grid-cols-2 gap-6"
      >
        <CriticalityDonut data={criticalityDistribution} />
        <StockStatusBar data={stockStatus} />
      </motion.div>

      {/* Quick Actions */}
      <motion.div variants={itemVariants}>
        <h2 className="text-lg font-semibold text-sanad-navy dark:text-white mb-4">
          Quick Actions
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <QuickActionCard
            title="Run Optimization"
            description="Calculate optimal stock levels and reorder points"
            color="cyan"
            onClick={() => {}}
          />
          <QuickActionCard
            title="Generate Forecast"
            description="Predict future demand using ML models"
            color="gold"
            onClick={() => {}}
          />
          <QuickActionCard
            title="Export Report"
            description="Download inventory status report"
            color="emerald"
            onClick={() => {}}
          />
        </div>
      </motion.div>

      {/* Out of Stock Table (if any) */}
      {outOfStockParts.length > 0 && (
        <motion.div variants={itemVariants} className="card overflow-hidden">
          <div className="p-4 border-b border-slate-200 dark:border-slate-700/50">
            <h3 className="font-semibold text-sanad-navy dark:text-white">
              Out of Stock Items
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-800/50">
                  <th className="table-header table-cell text-left">Component ID</th>
                  <th className="table-header table-cell text-left">Part Name</th>
                  <th className="table-header table-cell text-left">Model</th>
                  <th className="table-header table-cell text-left">Criticality</th>
                  <th className="table-header table-cell text-right">Lead Time</th>
                </tr>
              </thead>
              <tbody>
                {outOfStockParts.slice(0, 5).map((part) => (
                  <tr key={part.component_id} className="table-row">
                    <td className="table-cell font-mono text-sm">
                      {part.component_id}
                    </td>
                    <td className="table-cell font-medium">{part.part_name}</td>
                    <td className="table-cell text-slate-500 dark:text-slate-400">
                      {part.model}
                    </td>
                    <td className="table-cell">
                      <span
                        className={`badge ${
                          part.criticality === 'Flight Critical'
                            ? 'badge-danger'
                            : part.criticality === 'Mission Critical'
                            ? 'badge-gold'
                            : part.criticality === 'Essential'
                            ? 'badge-warning'
                            : 'badge-info'
                        }`}
                      >
                        {part.criticality}
                      </span>
                    </td>
                    <td className="table-cell text-right">
                      {part.lead_time_days} days
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {outOfStockParts.length > 5 && (
            <div className="p-4 border-t border-slate-200 dark:border-slate-700/50">
              <button className="text-sm text-sanad-cyan hover:underline flex items-center gap-1">
                View all {outOfStockParts.length} items
                <ArrowRight size={14} />
              </button>
            </div>
          )}
        </motion.div>
      )}
    </motion.div>
  );
};

// Quick Action Card Component
const QuickActionCard: React.FC<{
  title: string;
  description: string;
  color: 'cyan' | 'gold' | 'emerald';
  onClick: () => void;
}> = ({ title, description, color, onClick }) => {
  const colorClasses = {
    cyan: 'from-sanad-cyan to-primary-600 shadow-sanad-cyan/20',
    gold: 'from-sanad-gold to-accent-600 shadow-sanad-gold/20',
    emerald: 'from-emerald-500 to-emerald-600 shadow-emerald-500/20',
  };

  return (
    <motion.button
      onClick={onClick}
      className="card p-5 text-left group hover:shadow-lg transition-all duration-200"
      whileHover={{ y: -2 }}
      whileTap={{ scale: 0.98 }}
    >
      <div
        className={`w-10 h-10 rounded-lg bg-gradient-to-br ${colorClasses[color]} shadow-lg flex items-center justify-center mb-3`}
      >
        <ArrowRight
          size={18}
          className="text-white transform group-hover:translate-x-1 transition-transform"
        />
      </div>
      <h4 className="font-semibold text-sanad-navy dark:text-white mb-1">
        {title}
      </h4>
      <p className="text-sm text-slate-500 dark:text-slate-400">{description}</p>
    </motion.button>
  );
};
