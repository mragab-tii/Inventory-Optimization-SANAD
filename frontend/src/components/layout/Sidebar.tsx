import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  LayoutDashboard,
  Package,
  Brain,
  Calculator,
  ShoppingCart,
  BarChart3,
  Bot,
  Settings,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

interface SidebarProps {
  isCollapsed: boolean;
  onToggle: () => void;
}

const navItems = [
  { path: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/inventory', icon: Package, label: 'Inventory Browser' },
  { path: '/ml-forecast', icon: Brain, label: 'ML Forecast' },
  { path: '/optimization', icon: Calculator, label: 'Optimization' },
  { path: '/reorder', icon: ShoppingCart, label: 'Reorder' },
  { path: '/abc-analysis', icon: BarChart3, label: 'ABC Analysis' },
  { path: '/ai-assistant', icon: Bot, label: 'AI Assistant' },
  { path: '/settings', icon: Settings, label: 'Settings' },
];

export const Sidebar: React.FC<SidebarProps> = ({ isCollapsed, onToggle }) => {
  const location = useLocation();

  return (
    <>
    <motion.aside
      initial={false}
      animate={{ width: isCollapsed ? 68: 256 }}
      transition={{ duration: 0.3, ease: 'easeInOut' }}
      className="fixed left-0 top-0 h-screen bg-surface-light dark:bg-surface-dark border-r border-slate-200 dark:border-slate-700/50 z-40 flex flex-col overflow-hidden"
    >
      {/* Logo Section */}
      <div
        className="py-4 flex items-center border-b border-slate-200 dark:border-slate-700/50"
        style={{
          overflow: 'hidden',
          justifyContent: 'flex-start',
          minWidth: '256px'
        }}
      >
        <img
          src="/sanad-logo.svg"
          alt="Sanad - A Mubadala Company"
          style={{
            width: '5000px',
            height: 'auto',
            maxWidth: 'none',
            marginLeft: '10px',
            clipPath: 'inset(0 0 40% 0)',
            marginBottom: '-30%'
          }}
        />
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 px-3 overflow-y-auto">
        <ul className="space-y-1">
          {navItems.map((item) => {
            const isActive = location.pathname === item.path;
            const Icon = item.icon;

            return (
              <li key={item.path}>
                <NavLink
                  to={item.path}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-200 group relative ${
                    isActive
                      ? 'bg-primary-50 dark:bg-primary-900/20 text-sanad-cyan'
                      : 'text-slate-600 dark:text-slate-400 hover:text-sanad-navy dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800'
                  }`}
                >
                  {/* Active indicator */}
                  {isActive && (
                    <motion.div
                      layoutId="activeIndicator"
                      className="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-6 bg-sanad-cyan rounded-r-full"
                      transition={{ duration: 0.2 }}
                    />
                  )}

                  <Icon
                    size={20}
                    className={`flex-shrink-0 ${
                      isActive ? 'text-sanad-cyan' : 'group-hover:text-sanad-cyan'
                    }`}
                  />

                  <AnimatePresence mode="wait">
                    {!isCollapsed && (
                      <motion.span
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: -10 }}
                        transition={{ duration: 0.2 }}
                        className="font-medium text-sm whitespace-nowrap"
                      >
                        {item.label}
                      </motion.span>
                    )}
                  </AnimatePresence>

                  {/* Tooltip for collapsed state */}
                  {isCollapsed && (
                    <div className="absolute left-full ml-2 px-2 py-1 bg-sanad-navy dark:bg-slate-700 text-white text-sm rounded-md opacity-0 group-hover:opacity-100 pointer-events-none whitespace-nowrap z-50 transition-opacity">
                      {item.label}
                    </div>
                  )}
                </NavLink>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* User Section */}
      <div className="p-3 border-t border-slate-200 dark:border-slate-700/50">
        <div
          className={`flex items-center gap-3 p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer transition-colors ${
            isCollapsed ? 'justify-center' : ''
          }`}
        >
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-sanad-gold to-accent-600 flex items-center justify-center text-white font-medium text-sm">
            SA
          </div>

          <AnimatePresence mode="wait">
            {!isCollapsed && (
              <motion.div
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                transition={{ duration: 0.2 }}
                className="flex-1 min-w-0"
              >
                <p className="font-medium text-sm text-sanad-navy dark:text-white truncate">
                  System Admin
                </p>
                <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                  admin@sanad.ae
                </p>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

    </motion.aside>
      {/* Collapse Toggle */}
      <motion.button
        onClick={onToggle}
        initial={false}
        animate={{ left: isCollapsed ? 72 : 253 }}
        transition={{ duration: 0.3, ease: 'easeInOut' }}
        className="fixed top-20 w-6 h-6 bg-surface-light dark:bg-surface-dark border border-slate-200 dark:border-slate-700 rounded-full flex items-center justify-center shadow-sm hover:shadow-md transition-shadow z-50"
      >
        {isCollapsed ? (
          <ChevronRight size={14} className="text-slate-600 dark:text-slate-400" />
        ) : (
          <ChevronLeft size={14} className="text-slate-600 dark:text-slate-400" />
        )}
      </motion.button>
    </>
  );
};
