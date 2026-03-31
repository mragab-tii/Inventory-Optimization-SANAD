import React from 'react';
import { Moon, Sun, Monitor, Bell, Database, Shield } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

export const Settings: React.FC = () => {
  const { theme, setTheme } = useTheme();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-sanad-navy dark:text-white">
          Settings
        </h1>
        <p className="text-slate-500 dark:text-slate-400 mt-1">
          Configure application preferences
        </p>
      </div>

      {/* Appearance Settings */}
      <div className="card p-6">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sanad-cyan to-primary-600 flex items-center justify-center">
            <Sun size={20} className="text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-sanad-navy dark:text-white">
              Appearance
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Customize how the app looks
            </p>
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-600 dark:text-slate-400 mb-3">
              Theme
            </label>
            <div className="grid grid-cols-3 gap-3">
              <button
                onClick={() => setTheme('light')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  theme === 'light'
                    ? 'border-sanad-cyan bg-sanad-cyan/5'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
              >
                <Sun size={24} className={theme === 'light' ? 'text-sanad-cyan' : 'text-slate-400'} />
                <span className={`text-sm font-medium ${theme === 'light' ? 'text-sanad-cyan' : 'text-slate-600 dark:text-slate-400'}`}>
                  Light
                </span>
              </button>

              <button
                onClick={() => setTheme('dark')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  theme === 'dark'
                    ? 'border-sanad-cyan bg-sanad-cyan/5'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
              >
                <Moon size={24} className={theme === 'dark' ? 'text-sanad-cyan' : 'text-slate-400'} />
                <span className={`text-sm font-medium ${theme === 'dark' ? 'text-sanad-cyan' : 'text-slate-600 dark:text-slate-400'}`}>
                  Dark
                </span>
              </button>

              <button
                onClick={() => setTheme('system')}
                className={`flex flex-col items-center gap-2 p-4 rounded-lg border-2 transition-all ${
                  theme === 'system'
                    ? 'border-sanad-cyan bg-sanad-cyan/5'
                    : 'border-slate-200 dark:border-slate-700 hover:border-slate-300 dark:hover:border-slate-600'
                }`}
              >
                <Monitor size={24} className={theme === 'system' ? 'text-sanad-cyan' : 'text-slate-400'} />
                <span className={`text-sm font-medium ${theme === 'system' ? 'text-sanad-cyan' : 'text-slate-600 dark:text-slate-400'}`}>
                  System
                </span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Notifications Settings */}
      <div className="card p-6">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-sanad-gold to-accent-600 flex items-center justify-center">
            <Bell size={20} className="text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-sanad-navy dark:text-white">
              Notifications
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Configure alert preferences
            </p>
          </div>
        </div>

        <div className="space-y-4">
          <SettingToggle
            label="Low Stock Alerts"
            description="Get notified when items fall below minimum stock level"
            defaultChecked
          />
          <SettingToggle
            label="Critical Stock Alerts"
            description="Immediate alerts for flight-critical components"
            defaultChecked
          />
          <SettingToggle
            label="Reorder Reminders"
            description="Reminders for items approaching reorder point"
            defaultChecked={false}
          />
        </div>
      </div>

      {/* Data Settings */}
      <div className="card p-6">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-emerald-500 to-emerald-600 flex items-center justify-center">
            <Database size={20} className="text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-sanad-navy dark:text-white">
              Data
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Manage data sources and exports
            </p>
          </div>
        </div>

        <div className="space-y-4">
          <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg">
            <div>
              <p className="font-medium text-sanad-navy dark:text-white">Data Source</p>
              <p className="text-sm text-slate-500 dark:text-slate-400">components.csv</p>
            </div>
            <button className="btn-secondary text-sm">Reload Data</button>
          </div>
        </div>
      </div>

      {/* About Section */}
      <div className="card p-6">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-purple-500 to-purple-600 flex items-center justify-center">
            <Shield size={20} className="text-white" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-sanad-navy dark:text-white">
              About
            </h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Application information
            </p>
          </div>
        </div>

        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-500 dark:text-slate-400">Version</span>
            <span className="text-sanad-navy dark:text-white font-medium">1.0.0</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500 dark:text-slate-400">Application</span>
            <span className="text-sanad-navy dark:text-white font-medium">SANAD Inventory Optimization</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500 dark:text-slate-400">Framework</span>
            <span className="text-sanad-navy dark:text-white font-medium">React 18 + TypeScript</span>
          </div>
        </div>
      </div>
    </div>
  );
};

// Toggle Component
const SettingToggle: React.FC<{
  label: string;
  description: string;
  defaultChecked?: boolean;
}> = ({ label, description, defaultChecked = false }) => {
  const [checked, setChecked] = React.useState(defaultChecked);

  return (
    <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-800/50 rounded-lg">
      <div>
        <p className="font-medium text-sanad-navy dark:text-white">{label}</p>
        <p className="text-sm text-slate-500 dark:text-slate-400">{description}</p>
      </div>
      <button
        onClick={() => setChecked(!checked)}
        className={`relative w-12 h-6 rounded-full transition-colors ${
          checked ? 'bg-sanad-cyan' : 'bg-slate-300 dark:bg-slate-600'
        }`}
      >
        <span
          className={`absolute top-1 w-4 h-4 bg-white rounded-full transition-transform ${
            checked ? 'translate-x-7' : 'translate-x-1'
          }`}
        />
      </button>
    </div>
  );
};
