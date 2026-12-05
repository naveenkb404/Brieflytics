import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle } from 'lucide-react';

const STATUS_CONFIG = {
  confirmed: {
    label: 'Confirmed',
    icon: CheckCircle2,
    classes:
      'bg-emerald-500/12 text-emerald-300 border-emerald-500/30 hover:bg-emerald-500/20',
    dot: 'bg-emerald-400',
  },
  unclear: {
    label: 'Unclear',
    icon: AlertTriangle,
    classes:
      'bg-amber-500/12 text-amber-300 border-amber-500/30 hover:bg-amber-500/20',
    dot: 'bg-amber-400',
  },
  missing: {
    label: 'Missing',
    icon: XCircle,
    classes:
      'bg-rose-500/12 text-rose-300 border-rose-500/30 hover:bg-rose-500/20',
    dot: 'bg-rose-400',
  },
};

/**
 * Dedicated requirement classification badge for Confirmed, Unclear, and Missing states.
 */
export function StatusBadge({ status = 'confirmed', count, showIcon = true, className = '' }) {
  const key = status.toLowerCase();
  const config = STATUS_CONFIG[key] || STATUS_CONFIG.confirmed;
  const Icon = config.icon;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium transition-colors duration-200 ${config.classes} ${className}`}
    >
      {showIcon ? (
        <Icon className="h-3.5 w-3.5 shrink-0" />
      ) : (
        <span className={`h-1.5 w-1.5 rounded-full ${config.dot}`} />
      )}
      <span>{config.label}</span>
      {typeof count === 'number' && (
        <span className="ml-0.5 rounded-full bg-black/25 px-1.5 py-0.2 text-[11px] font-semibold">
          {count}
        </span>
      )}
    </span>
  );
}
