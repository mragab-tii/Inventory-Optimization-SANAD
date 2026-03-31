import React, { createContext, useContext, useEffect, useState } from 'react';
import Papa from 'papaparse';
import type { Component, KPIData, StockStatus, CriticalityDistribution } from '../types';

interface DataContextType {
  components: Component[];
  isLoading: boolean;
  error: string | null;
  kpiData: KPIData;
  stockStatus: StockStatus;
  criticalityDistribution: CriticalityDistribution;
  refreshData: () => void;
}

const DataContext = createContext<DataContextType | undefined>(undefined);

// CSV file path - hardcoded as requested
const CSV_PATH = '/data/components.csv';

export const DataProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [components, setComponents] = useState<Component[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch(CSV_PATH);
      if (!response.ok) {
        throw new Error('Failed to load components data');
      }
      const csvText = await response.text();

      Papa.parse<Component>(csvText, {
        header: true,
        dynamicTyping: true,
        skipEmptyLines: true,
        complete: (results) => {
          if (results.errors.length > 0) {
            console.warn('CSV parsing warnings:', results.errors);
          }

          // Clean and transform data
          const cleanedData = results.data.map((row) => ({
            ...row,
            failure_impact_score: row.failure_impact_score || 5,
            avg_monthly_demand: row.avg_monthly_demand || 0,
            demand_cv: row.demand_cv || 0.5,
            demand_trend: row.demand_trend || 0,
            seasonality_strength: row.seasonality_strength || 0,
          }));

          setComponents(cleanedData);
          setIsLoading(false);
        },
        error: (err: Error) => {
          setError(`Failed to parse CSV: ${err.message}`);
          setIsLoading(false);
        },
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unknown error loading data');
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Calculate KPI data
  const kpiData: KPIData = React.useMemo(() => {
    if (components.length === 0) {
      return {
        totalInventoryValue: 0,
        totalParts: 0,
        outOfStock: 0,
        lowStock: 0,
        criticalParts: 0,
        avgLeadTime: 0,
        serviceLevel: 0,
      };
    }

    const totalValue = components.reduce(
      (sum, c) => sum + (c.unit_cost * c.current_stock),
      0
    );
    const outOfStock = components.filter((c) => c.current_stock === 0).length;
    const lowStock = components.filter(
      (c) => c.current_stock > 0 && c.current_stock <= c.min_stock_level
    ).length;
    const criticalParts = components.filter(
      (c) => c.criticality === 'Flight Critical' || c.criticality === 'Mission Critical'
    ).length;
    const avgLeadTime = components.reduce((sum, c) => sum + c.lead_time_days, 0) / components.length;

    // Calculate service level based on stock coverage
    const adequateStock = components.filter((c) => c.current_stock >= c.reorder_point).length;
    const serviceLevel = (adequateStock / components.length) * 100;

    return {
      totalInventoryValue: totalValue,
      totalParts: components.length,
      outOfStock,
      lowStock,
      criticalParts,
      avgLeadTime,
      serviceLevel,
    };
  }, [components]);

  // Calculate stock status
  const stockStatus: StockStatus = React.useMemo(() => {
    if (components.length === 0) {
      return { outOfStock: 0, lowStock: 0, ok: 0, overstocked: 0 };
    }

    return {
      outOfStock: components.filter((c) => c.current_stock === 0).length,
      lowStock: components.filter(
        (c) => c.current_stock > 0 && c.current_stock <= c.min_stock_level
      ).length,
      ok: components.filter(
        (c) => c.current_stock > c.min_stock_level && c.current_stock <= c.max_stock_level
      ).length,
      overstocked: components.filter((c) => c.current_stock > c.max_stock_level).length,
    };
  }, [components]);

  // Calculate criticality distribution
  const criticalityDistribution: CriticalityDistribution = React.useMemo(() => {
    if (components.length === 0) {
      return { flightCritical: 0, missionCritical: 0, essential: 0, nonEssential: 0 };
    }

    return {
      flightCritical: components.filter((c) => c.criticality === 'Flight Critical').length,
      missionCritical: components.filter((c) => c.criticality === 'Mission Critical').length,
      essential: components.filter((c) => c.criticality === 'Essential').length,
      nonEssential: components.filter((c) => c.criticality === 'Non-Essential').length,
    };
  }, [components]);

  return (
    <DataContext.Provider
      value={{
        components,
        isLoading,
        error,
        kpiData,
        stockStatus,
        criticalityDistribution,
        refreshData: loadData,
      }}
    >
      {children}
    </DataContext.Provider>
  );
};

export const useData = () => {
  const context = useContext(DataContext);
  if (!context) {
    throw new Error('useData must be used within a DataProvider');
  }
  return context;
};
