import React from 'react';

const PADDING_MAP = {
  none: 'p-0',
  sm: 'p-4',
  md: 'p-6',
  lg: 'p-8',
};

/**
 * Reusable translucent dark glass card with optional interactive hover micro-interactions.
 */
export function GlassCard({
  children,
  className = '',
  interactive = false,
  padding = 'md',
  as: Component = 'div',
  ...props
}) {
  return (
    <Component
      className={`glass-surface rounded-2xl ${PADDING_MAP[padding] || PADDING_MAP.md} ${
        interactive ? 'glass-surface-interactive cursor-pointer' : ''
      } ${className}`}
      {...props}
    >
      {children}
    </Component>
  );
}
