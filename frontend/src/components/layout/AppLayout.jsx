import React, { useState } from 'react';
import { Outlet, Link } from 'react-router-dom';
import { Menu, Plus } from 'lucide-react';
import { Sidebar } from './Sidebar';
import { Button, Badge, ThemeToggle } from '../ui';

/**
 * Reusable workspace application layout with responsive sidebar and top utility bar.
 */
export function AppLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="flex min-h-screen bg-[#060914] text-slate-100 overflow-x-clip">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Workspace Bar — scrolls naturally alongside workspace */}
        <header className="relative z-30 flex h-16 shrink-0 items-center justify-between border-b border-white/[0.06] bg-[#060914]/80 px-4 backdrop-blur-xl sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-white/10 bg-white/[0.04] p-2 text-slate-300 transition-colors hover:bg-white/[0.08] hover:text-white lg:hidden"
              aria-label="Open sidebar"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Badge variant="cyan" className="hidden sm:inline-flex">
              Workspace Preview
            </Badge>
            <span className="text-xs font-medium uppercase tracking-[0.16em] text-slate-400">
              Clarity Before Commitment
            </span>
          </div>

          <div className="flex items-center gap-3">
            <ThemeToggle />
            <Link to="/workspace">
              <Button variant="primary" size="sm" icon={Plus}>
                New Brief
              </Button>
            </Link>
          </div>
        </header>

        {/* Main Workspace Content */}
        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-6xl">{children || <Outlet />}</div>
        </main>
      </div>
    </div>
  );
}
