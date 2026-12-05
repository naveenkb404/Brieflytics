import React, { createContext, useContext, useState, useCallback } from 'react';
import { CheckCircle2, Info, AlertTriangle, X } from 'lucide-react';

const ToastContext = createContext(null);

const TOAST_STYLES = {
  success: {
    icon: CheckCircle2,
    classes: 'border-emerald-400/35 bg-[#0a1622]/95 text-emerald-200',
    iconColor: 'text-emerald-400',
  },
  info: {
    icon: Info,
    classes: 'border-cyan-400/35 bg-[#0a1426]/95 text-cyan-100',
    iconColor: 'text-cyan-400',
  },
  warning: {
    icon: AlertTriangle,
    classes: 'border-amber-400/35 bg-[#17130c]/95 text-amber-200',
    iconColor: 'text-amber-400',
  },
};

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const showToast = useCallback(
    (message, type = 'success') => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev, { id, message, type }]);
      setTimeout(() => {
        dismissToast(id);
      }, 3200);
    },
    [dismissToast]
  );

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      {/* Toast Viewport */}
      <div
        aria-live="polite"
        className="no-print fixed bottom-5 right-5 z-[100] flex max-w-sm flex-col gap-2.5"
      >
        {toasts.map((toast) => {
          const style = TOAST_STYLES[toast.type] || TOAST_STYLES.info;
          const Icon = style.icon;
          return (
            <div
              key={toast.id}
              className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-sm shadow-2xl backdrop-blur-xl transition-all duration-300 ${style.classes}`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${style.iconColor}`} />
              <span className="flex-1 text-xs font-medium sm:text-sm">{toast.message}</span>
              <button
                type="button"
                onClick={() => dismissToast(toast.id)}
                aria-label="Dismiss notification"
                className="cursor-pointer rounded p-0.5 text-slate-400 hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return ctx;
}
