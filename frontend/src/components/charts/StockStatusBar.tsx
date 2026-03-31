import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { useTheme } from '../../context/ThemeContext';
import type { StockStatus } from '../../types';

interface StockStatusBarProps {
  data: StockStatus;
}

const COLORS = {
  outOfStock: '#ef4444',
  lowStock: '#f59e0b',
  ok: '#10b981',
  overstocked: '#00a9e0',
};

export const StockStatusBar: React.FC<StockStatusBarProps> = ({ data }) => {
  const { isDark } = useTheme();

  const chartData = [
    { name: 'Out of Stock', value: data.outOfStock, color: COLORS.outOfStock },
    { name: 'Low Stock', value: data.lowStock, color: COLORS.lowStock },
    { name: 'OK', value: data.ok, color: COLORS.ok },
    { name: 'Overstocked', value: data.overstocked, color: COLORS.overstocked },
  ];

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="card p-3 shadow-lg">
          <p className="font-medium text-sm">{label}</p>
          <p
            className="text-lg font-bold"
            style={{ color: payload[0].payload.color }}
          >
            {payload[0].value} parts
          </p>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="card p-6 h-full">
      <h3 className="text-lg font-semibold mb-4 text-sanad-navy dark:text-white">
        Stock Status Distribution
      </h3>

      <div className="h-[280px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 10, right: 30, left: 80, bottom: 10 }}
          >
            <CartesianGrid
              strokeDasharray="3 3"
              horizontal={true}
              vertical={false}
              stroke={isDark ? '#334155' : '#e2e8f0'}
            />
            <XAxis
              type="number"
              tick={{ fill: isDark ? '#94a3b8' : '#64748b', fontSize: 12 }}
              axisLine={{ stroke: isDark ? '#334155' : '#e2e8f0' }}
            />
            <YAxis
              type="category"
              dataKey="name"
              tick={{ fill: isDark ? '#94a3b8' : '#64748b', fontSize: 12 }}
              axisLine={{ stroke: isDark ? '#334155' : '#e2e8f0' }}
              width={75}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: isDark ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)' }} />
            <Bar
              dataKey="value"
              radius={[0, 4, 4, 0]}
              animationBegin={0}
              animationDuration={800}
            >
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap justify-center gap-4 mt-4">
        {chartData.map((item, index) => (
          <div key={index} className="flex items-center gap-2">
            <span
              className="w-3 h-3 rounded"
              style={{ backgroundColor: item.color }}
            />
            <span className="text-sm text-slate-600 dark:text-slate-400">
              {item.name}: <span className="font-medium">{item.value}</span>
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};
