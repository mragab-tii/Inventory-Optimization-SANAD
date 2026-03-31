import React from 'react';

type BadgeVariant = 'success' | 'warning' | 'danger' | 'info' | 'gold' | 'default';

interface BadgeProps {
  children: React.ReactNode;
  variant?: BadgeVariant;
  className?: string;
  dot?: boolean;
}

const variantClasses: Record<BadgeVariant, string> = {
  success: 'bg-emerald-100 dark:bg-emerald-900/30 text-emerald-700 dark:text-emerald-400',
  warning: 'bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-400',
  danger: 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400',
  info: 'bg-cyan-100 dark:bg-cyan-900/30 text-cyan-700 dark:text-cyan-400',
  gold: 'bg-accent-100 dark:bg-accent-900/30 text-accent-700 dark:text-accent-400',
  default: 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300',
};

const dotColors: Record<BadgeVariant, string> = {
  success: 'bg-emerald-500',
  warning: 'bg-amber-500',
  danger: 'bg-red-500',
  info: 'bg-cyan-500',
  gold: 'bg-accent-500',
  default: 'bg-slate-500',
};

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'default',
  className = '',
  dot = false,
}) => {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium ${variantClasses[variant]} ${className}`}
    >
      {dot && (
        <span className={`w-1.5 h-1.5 rounded-full ${dotColors[variant]}`} />
      )}
      {children}
    </span>
  );
};

// Specific badge components for common use cases
export const CriticalityBadge: React.FC<{ criticality: string }> = ({ criticality }) => {
  const variantMap: Record<string, BadgeVariant> = {
    'Flight Critical': 'danger',
    'Mission Critical': 'gold',
    'Essential': 'warning',
    'Non-Essential': 'default',
  };

  return (
    <Badge variant={variantMap[criticality] || 'default'} dot>
      {criticality}
    </Badge>
  );
};

export const ActionBadge: React.FC<{ action: string }> = ({ action }) => {
  const variantMap: Record<string, BadgeVariant> = {
    'ORDER NOW': 'danger',
    'ORDER NOW - OUT OF STOCK': 'danger',
    'ORDER SOON': 'warning',
    'OK': 'success',
    'OVERSTOCKED': 'info',
  };

  return (
    <Badge variant={variantMap[action] || 'default'}>
      {action}
    </Badge>
  );
};

export const StockStatusBadge: React.FC<{ current: number; min: number; max: number }> = ({
  current,
  min,
  max,
}) => {
  if (current === 0) {
    return <Badge variant="danger">Out of Stock</Badge>;
  }
  if (current <= min) {
    return <Badge variant="warning">Low Stock</Badge>;
  }
  if (current > max) {
    return <Badge variant="info">Overstocked</Badge>;
  }
  return <Badge variant="success">In Stock</Badge>;
};

export const TrendBadge: React.FC<{ trend: string }> = ({ trend }) => {
  const variantMap: Record<string, BadgeVariant> = {
    'Increasing': 'warning',
    'Stable': 'success',
    'Decreasing': 'info',
  };

  const icons: Record<string, string> = {
    'Increasing': '↑',
    'Stable': '→',
    'Decreasing': '↓',
  };

  return (
    <Badge variant={variantMap[trend] || 'default'}>
      {icons[trend]} {trend}
    </Badge>
  );
};
