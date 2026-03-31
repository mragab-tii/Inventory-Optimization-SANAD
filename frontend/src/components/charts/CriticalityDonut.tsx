import React from 'react';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Legend,
  Tooltip,
} from 'recharts';
import { useTheme } from '../../context/ThemeContext';
import type { CriticalityDistribution } from '../../types';

interface CriticalityDonutProps {
  data: CriticalityDistribution;
}

const COLORS = {
  light: {
    flightCritical: '#ef4444',
    missionCritical: '#d4af37',
    essential: '#f59e0b',
    nonEssential: '#64748b',
  },
  dark: {
    flightCritical: '#f87171',
    missionCritical: '#fbbf24',
    essential: '#fbbf24',
    nonEssential: '#94a3b8',
  },
};

export const CriticalityDonut: React.FC<CriticalityDonutProps> = ({ data }) => {
  const { isDark } = useTheme();
  const colors = isDark ? COLORS.dark : COLORS.light;

  const chartData = [
    { name: 'Flight Critical', value: data.flightCritical, color: colors.flightCritical },
    { name: 'Mission Critical', value: data.missionCritical, color: colors.missionCritical },
    { name: 'Essential', value: data.essential, color: colors.essential },
    { name: 'Non-Essential', value: data.nonEssential, color: colors.nonEssential },
  ].filter((item) => item.value > 0);

  const total = chartData.reduce((sum, item) => sum + item.value, 0);

  const CustomTooltip = ({ active, payload }: any) => {
    if (active && payload && payload.length) {
      const item = payload[0];
      const percentage = ((item.value / total) * 100).toFixed(1);
      return (
        <div className="card p-3 shadow-lg">
          <p className="font-medium text-sm">{item.name}</p>
          <p className="text-lg font-bold" style={{ color: item.payload.color }}>
            {item.value} parts
          </p>
          <p className="text-xs text-slate-500">{percentage}% of total</p>
        </div>
      );
    }
    return null;
  };

  const renderLegend = (props: any) => {
    const { payload } = props;
    return (
      <ul className="flex flex-wrap justify-center gap-4 mt-4">
        {payload.map((entry: any, index: number) => (
          <li key={index} className="flex items-center gap-2">
            <span
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: entry.color }}
            />
            <span className="text-sm text-slate-600 dark:text-slate-400">
              {entry.value}
            </span>
          </li>
        ))}
      </ul>
    );
  };

  return (
    <div className="card p-6 h-full">
      <h3 className="text-lg font-semibold mb-4 text-sanad-navy dark:text-white">
        Criticality Distribution
      </h3>

      <div className="h-[280px] relative">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={chartData}
              cx="50%"
              cy="45%"
              innerRadius={60}
              outerRadius={90}
              paddingAngle={2}
              dataKey="value"
              animationBegin={0}
              animationDuration={800}
            >
              {chartData.map((entry, index) => (
                <Cell
                  key={`cell-${index}`}
                  fill={entry.color}
                  stroke="transparent"
                />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
            <Legend content={renderLegend} />
          </PieChart>
        </ResponsiveContainer>

        {/* Center text */}
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none" style={{ marginTop: '-20px' }}>
          <div className="text-center">
            <p className="text-3xl font-bold text-sanad-navy dark:text-white">
              {total}
            </p>
            <p className="text-xs text-slate-500 dark:text-slate-400">Total Parts</p>
          </div>
        </div>
      </div>
    </div>
  );
};
