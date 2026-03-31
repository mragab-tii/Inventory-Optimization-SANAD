import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertTriangle, AlertCircle, CheckCircle, Info, X } from 'lucide-react';

type AlertVariant = 'danger' | 'warning' | 'success' | 'info';

interface AlertBannerProps {
  variant: AlertVariant;
  title: string;
  message: string;
  dismissible?: boolean;
  onDismiss?: () => void;
  action?: {
    label: string;
    onClick: () => void;
  };
  className?: string;
}

const variantConfig = {
  danger: {
    bgClass: 'bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800/50',
    iconClass: 'text-red-600 dark:text-red-400',
    titleClass: 'text-red-800 dark:text-red-300',
    textClass: 'text-red-700 dark:text-red-400',
    Icon: AlertCircle,
  },
  warning: {
    bgClass: 'bg-amber-50 dark:bg-amber-900/20 border-amber-200 dark:border-amber-800/50',
    iconClass: 'text-amber-600 dark:text-amber-400',
    titleClass: 'text-amber-800 dark:text-amber-300',
    textClass: 'text-amber-700 dark:text-amber-400',
    Icon: AlertTriangle,
  },
  success: {
    bgClass: 'bg-emerald-50 dark:bg-emerald-900/20 border-emerald-200 dark:border-emerald-800/50',
    iconClass: 'text-emerald-600 dark:text-emerald-400',
    titleClass: 'text-emerald-800 dark:text-emerald-300',
    textClass: 'text-emerald-700 dark:text-emerald-400',
    Icon: CheckCircle,
  },
  info: {
    bgClass: 'bg-cyan-50 dark:bg-cyan-900/20 border-cyan-200 dark:border-cyan-800/50',
    iconClass: 'text-cyan-600 dark:text-cyan-400',
    titleClass: 'text-cyan-800 dark:text-cyan-300',
    textClass: 'text-cyan-700 dark:text-cyan-400',
    Icon: Info,
  },
};

export const AlertBanner: React.FC<AlertBannerProps> = ({
  variant,
  title,
  message,
  dismissible = false,
  onDismiss,
  action,
  className = '',
}) => {
  const config = variantConfig[variant];
  const IconComponent = config.Icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: -10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className={`rounded-xl border p-4 ${config.bgClass} ${className}`}
    >
      <div className="flex items-start gap-4">
        <div className={`flex-shrink-0 ${config.iconClass}`}>
          <IconComponent size={24} />
        </div>

        <div className="flex-1 min-w-0">
          <h4 className={`font-semibold ${config.titleClass}`}>{title}</h4>
          <p className={`text-sm mt-1 ${config.textClass}`}>{message}</p>

          {action && (
            <button
              onClick={action.onClick}
              className={`mt-3 text-sm font-medium underline underline-offset-2 hover:no-underline ${config.titleClass}`}
            >
              {action.label}
            </button>
          )}
        </div>

        {dismissible && onDismiss && (
          <button
            onClick={onDismiss}
            className={`flex-shrink-0 p-1 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-colors ${config.iconClass}`}
          >
            <X size={18} />
          </button>
        )}
      </div>
    </motion.div>
  );
};

// Multi-alert component for showing multiple alerts
interface MultiAlertProps {
  alerts: Array<{
    id: string;
    variant: AlertVariant;
    title: string;
    message: string;
  }>;
  onDismiss?: (id: string) => void;
}

export const MultiAlert: React.FC<MultiAlertProps> = ({ alerts, onDismiss }) => {
  return (
    <div className="space-y-3">
      <AnimatePresence mode="popLayout">
        {alerts.map((alert) => (
          <AlertBanner
            key={alert.id}
            variant={alert.variant}
            title={alert.title}
            message={alert.message}
            dismissible={!!onDismiss}
            onDismiss={() => onDismiss?.(alert.id)}
          />
        ))}
      </AnimatePresence>
    </div>
  );
};
