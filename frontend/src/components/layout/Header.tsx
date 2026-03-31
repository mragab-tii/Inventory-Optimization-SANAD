import React, { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Search,
  Bell,
  Sun,
  Moon,
  Monitor,
  ChevronRight,
  Command,
} from 'lucide-react';
import { useTheme } from '../../context/ThemeContext';

const routeTitles: Record<string, { title: string; breadcrumb: string[] }> = {
  '/': { title: 'Dashboard', breadcrumb: ['Home', 'Dashboard'] },
  '/inventory': { title: 'Inventory Browser', breadcrumb: ['Home', 'Inventory Browser'] },
  '/forecast': { title: 'Demand Forecast', breadcrumb: ['Home', 'Forecasting', 'Demand Forecast'] },
  '/ml-forecast': { title: 'ML Forecast', breadcrumb: ['Home', 'Forecasting', 'ML Forecast'] },
  '/optimization': { title: 'Optimization Engine', breadcrumb: ['Home', 'Optimization Engine'] },
  '/reorder': { title: 'Reorder Management', breadcrumb: ['Home', 'Reorder Management'] },
  '/abc': { title: 'ABC Analysis', breadcrumb: ['Home', 'Analysis', 'ABC Analysis'] },
  '/settings': { title: 'Settings', breadcrumb: ['Home', 'Settings'] },
};

interface HeaderProps {
  sidebarCollapsed: boolean;
}

export const Header: React.FC<HeaderProps> = ({ sidebarCollapsed }) => {
  const location = useLocation();
  const { theme, setTheme, isDark } = useTheme();
  const [showThemeMenu, setShowThemeMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);

  const currentRoute = routeTitles[location.pathname] || {
    title: 'Page',
    breadcrumb: ['Home'],
  };

  const themeOptions = [
    { value: 'light', icon: Sun, label: 'Light' },
    { value: 'dark', icon: Moon, label: 'Dark' },
    { value: 'system', icon: Monitor, label: 'System' },
  ] as const;

  const notifications = [
    { id: 1, title: '5 parts out of stock', type: 'danger', time: '2 min ago' },
    { id: 2, title: '12 parts need reorder', type: 'warning', time: '1 hour ago' },
    { id: 3, title: 'Optimization complete', type: 'success', time: '3 hours ago' },
  ];

  return (
    <motion.header
      initial={false}
      animate={{ marginLeft: sidebarCollapsed ? 72 : 256 }}
      transition={{ duration: 0.3, ease: 'easeInOut' }}
      className="fixed top-0 right-0 left-0 h-16 glass z-30"
    >
      <div className="h-full px-6 flex items-center justify-between">
        {/* Left: Breadcrumbs */}
        <div className="flex items-center gap-2">
          {currentRoute.breadcrumb.map((item, index) => (
            <React.Fragment key={index}>
              {index > 0 && (
                <ChevronRight size={14} className="text-slate-400" />
              )}
              <span
                className={`text-sm ${
                  index === currentRoute.breadcrumb.length - 1
                    ? 'font-medium text-sanad-navy dark:text-white'
                    : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                {item}
              </span>
            </React.Fragment>
          ))}
        </div>

        {/* Right: Actions */}
        <div className="flex items-center gap-3">
          {/* Search */}
          <div className="relative hidden md:block">
            <Search
              size={16}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              placeholder="Search components..."
              className="input w-64 h-9 text-sm"
              style={{ paddingLeft: '36px', paddingRight: '48px' }}
            />
            <div className="absolute right-3 top-1/2 -translate-y-1/2 flex items-center gap-0.5 text-slate-400">
              <Command size={12} />
              <span className="text-xs">K</span>
            </div>
          </div>

          {/* Notifications */}
          <div className="relative">
            <button
              onClick={() => setShowNotifications(!showNotifications)}
              className="relative p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              <Bell size={20} className="text-slate-600 dark:text-slate-400" />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full" />
            </button>

            {/* Notifications Dropdown */}
            {showNotifications && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setShowNotifications(false)}
                />
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 10 }}
                  className="absolute right-0 top-full mt-2 w-80 card shadow-xl z-50"
                >
                  <div className="p-4 border-b border-slate-200 dark:border-slate-700/50">
                    <h4 className="font-semibold text-sanad-navy dark:text-white">
                      Notifications
                    </h4>
                  </div>
                  <div className="max-h-80 overflow-y-auto">
                    {notifications.map((notif) => (
                      <div
                        key={notif.id}
                        className="p-4 border-b border-slate-100 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/50 cursor-pointer transition-colors"
                      >
                        <div className="flex items-start gap-3">
                          <span
                            className={`w-2 h-2 rounded-full mt-2 flex-shrink-0 ${
                              notif.type === 'danger'
                                ? 'bg-red-500'
                                : notif.type === 'warning'
                                ? 'bg-amber-500'
                                : 'bg-emerald-500'
                            }`}
                          />
                          <div>
                            <p className="text-sm font-medium text-sanad-navy dark:text-white">
                              {notif.title}
                            </p>
                            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                              {notif.time}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="p-3 border-t border-slate-200 dark:border-slate-700/50">
                    <button className="text-sm text-sanad-cyan hover:underline w-full text-center">
                      View all notifications
                    </button>
                  </div>
                </motion.div>
              </>
            )}
          </div>

          {/* Theme Toggle */}
          <div className="relative">
            <button
              onClick={() => setShowThemeMenu(!showThemeMenu)}
              className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
            >
              {isDark ? (
                <Moon size={20} className="text-slate-600 dark:text-slate-400" />
              ) : (
                <Sun size={20} className="text-slate-600 dark:text-slate-400" />
              )}
            </button>

            {/* Theme Menu Dropdown */}
            {showThemeMenu && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setShowThemeMenu(false)}
                />
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: 10 }}
                  className="absolute right-0 top-full mt-2 w-40 card shadow-xl py-2 z-50"
                >
                  {themeOptions.map((option) => {
                    const Icon = option.icon;
                    return (
                      <button
                        key={option.value}
                        onClick={() => {
                          setTheme(option.value);
                          setShowThemeMenu(false);
                        }}
                        className={`w-full flex items-center gap-3 px-4 py-2 text-sm transition-colors ${
                          theme === option.value
                            ? 'text-sanad-cyan bg-primary-50 dark:bg-primary-900/20'
                            : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800'
                        }`}
                      >
                        <Icon size={16} />
                        {option.label}
                      </button>
                    );
                  })}
                </motion.div>
              </>
            )}
          </div>
        </div>
      </div>
    </motion.header>
  );
};
