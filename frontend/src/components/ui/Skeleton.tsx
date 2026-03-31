import React from 'react';
import { motion } from 'framer-motion';

interface SkeletonProps {
  className?: string;
  variant?: 'text' | 'circular' | 'rectangular';
  width?: string | number;
  height?: string | number;
}

export const Skeleton: React.FC<SkeletonProps> = ({
  className = '',
  variant = 'rectangular',
  width,
  height,
}) => {
  const baseClasses = 'skeleton';
  const variantClasses = {
    text: 'h-4 rounded',
    circular: 'rounded-full',
    rectangular: 'rounded-lg',
  };

  const style: React.CSSProperties = {
    width: width || '100%',
    height: height || (variant === 'text' ? '1rem' : '100%'),
  };

  return (
    <motion.div
      className={`${baseClasses} ${variantClasses[variant]} ${className}`}
      style={style}
      initial={{ opacity: 0.5 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5, repeat: Infinity, repeatType: 'reverse' }}
    />
  );
};

export const KPICardSkeleton: React.FC = () => (
  <div className="card p-6">
    <Skeleton variant="text" width="40%" height="0.75rem" className="mb-3" />
    <Skeleton variant="text" width="60%" height="2rem" className="mb-2" />
    <Skeleton variant="text" width="30%" height="0.75rem" />
  </div>
);

export const TableRowSkeleton: React.FC<{ columns?: number }> = ({ columns = 6 }) => (
  <tr className="table-row">
    {Array.from({ length: columns }).map((_, i) => (
      <td key={i} className="table-cell">
        <Skeleton variant="text" height="1rem" />
      </td>
    ))}
  </tr>
);

export const ChartSkeleton: React.FC<{ height?: string }> = ({ height = '300px' }) => (
  <div className="card p-6">
    <Skeleton variant="text" width="30%" height="1rem" className="mb-4" />
    <Skeleton variant="rectangular" height={height} />
  </div>
);

export const DashboardSkeleton: React.FC = () => (
  <div className="space-y-6">
    {/* KPI Cards */}
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5 gap-4">
      {Array.from({ length: 5 }).map((_, i) => (
        <KPICardSkeleton key={i} />
      ))}
    </div>

    {/* Alert Banner */}
    <Skeleton variant="rectangular" height="80px" className="rounded-xl" />

    {/* Charts */}
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <ChartSkeleton />
      <ChartSkeleton />
    </div>
  </div>
);
