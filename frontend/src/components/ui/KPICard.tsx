import React from 'react';
import { motion } from 'framer-motion';
import type { LucideIcon } from 'lucide-react';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface KPICardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon?: LucideIcon | React.FC<{ size?: number; className?: string }>;
  trend?: {
    value: number;
    label?: string;
  };
  accentColor?: 'cyan' | 'gold' | 'emerald' | 'red' | 'amber';
  className?: string;
}

const accentColors = {
  cyan: 'from-sanad-cyan to-primary-600',
  gold: 'from-sanad-gold to-accent-600',
  emerald: 'from-emerald-500 to-emerald-600',
  red: 'from-red-500 to-red-600',
  amber: 'from-amber-500 to-amber-600',
};

export const KPICard: React.FC<KPICardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  accentColor = 'cyan',
  className = '',
}) => {
  const TrendIcon = trend
    ? trend.value > 0
      ? TrendingUp
      : trend.value < 0
      ? TrendingDown
      : Minus
    : null;

  const trendColorClass = trend
    ? trend.value > 0
      ? 'text-emerald-500'
      : trend.value < 0
      ? 'text-red-500'
      : 'text-slate-500'
    : '';

  return (
    <motion.div
      className={`card p-6 relative overflow-hidden group ${className}`}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -2, boxShadow: '0 10px 40px -10px rgba(0, 169, 224, 0.2)' }}
      transition={{ duration: 0.2 }}
    >
      {/* Accent bar */}
      <div
        className={`absolute top-0 left-0 w-1 h-full bg-gradient-to-b ${accentColors[accentColor]}`}
      />

      {/* Background glow on hover */}
      <div
        className={`absolute -top-12 -right-12 w-32 h-32 bg-gradient-to-br ${accentColors[accentColor]} opacity-0 group-hover:opacity-10 blur-2xl transition-opacity duration-300`}
      />

      <div className="relative">
        <div className="flex items-start justify-between mb-3">
          <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider">
            {title}
          </p>
          {Icon && (
            <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
              <Icon size={16} />
            </div>
          )}
        </div>

        <div className="flex items-end justify-between">
          <div>
            <p className="text-2xl font-bold text-sanad-navy dark:text-white">
              {value}
            </p>
            {subtitle && (
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                {subtitle}
              </p>
            )}
          </div>

          {trend && TrendIcon && (
            <div className={`flex items-center gap-1 ${trendColorClass}`}>
              <TrendIcon size={14} />
              <span className="text-sm font-medium">
                {Math.abs(trend.value).toFixed(1)}%
              </span>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  );
};

// Large KPI variant for hero metrics
export const KPICardLarge: React.FC<KPICardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  accentColor = 'cyan',
  className = '',
}) => {
  return (
    <motion.div
      className={`card p-8 relative overflow-hidden ${className}`}
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3 }}
    >
      <div
        className={`absolute top-0 left-0 w-full h-1 bg-gradient-to-r ${accentColors[accentColor]}`}
      />

      <div className="flex items-center gap-4">
        {Icon && (
          <div
            className={`p-4 rounded-2xl bg-gradient-to-br ${accentColors[accentColor]} text-white shadow-lg`}
          >
            <Icon size={28} />
          </div>
        )}

        <div>
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400 mb-1">
            {title}
          </p>
          <p className="text-3xl font-bold text-sanad-navy dark:text-white">
            {value}
          </p>
          {subtitle && (
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
              {subtitle}
            </p>
          )}
        </div>
      </div>
    </motion.div>
  );
};
