import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { DataProvider } from './context/DataContext';
import { DashboardLayout } from './components/layout';
import {
  Dashboard,
  InventoryBrowser,
  MLForecast,
  Optimization,
  Reorder,
  ABCAnalysis,
  AIAssistant,
  Settings,
} from './pages';

function App() {
  return (
    <ThemeProvider>
      <DataProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<DashboardLayout />}>
              <Route index element={<Navigate to="/dashboard" replace />} />
              <Route path="dashboard" element={<Dashboard />} />
              <Route path="inventory" element={<InventoryBrowser />} />
              <Route path="ml-forecast" element={<MLForecast />} />
              <Route path="optimization" element={<Optimization />} />
              <Route path="reorder" element={<Reorder />} />
              <Route path="abc-analysis" element={<ABCAnalysis />} />
              <Route path="ai-assistant" element={<AIAssistant />} />
              <Route path="settings" element={<Settings />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </DataProvider>
    </ThemeProvider>
  );
}

export default App;
