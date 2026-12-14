import React from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  FileText,
  BarChart3,
  Info,
  LogOut,
  Sparkles,
  SearchCheck,
  FileCheck2,
  HelpCircle,
  Users,
  Flame,
  GitCompare,
  FileSignature,
  Settings,
  X,
} from 'lucide-react';
import { Logo } from '../ui';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';

const WORKSPACE_LINKS = [
  { label: 'Brief Builder', to: '/workspace', icon: Sparkles, end: true },
  { label: 'Analysis', to: '/analysis', icon: SearchCheck },
  { label: 'Project Brief', to: '/brief', icon: FileCheck2 },
  { label: 'Client Questions', to: '/questions', icon: HelpCircle },
  { label: 'Saved Briefs', to: '/workspace/briefs', icon: FileText },
  { label: 'Clarity Analytics', to: '/workspace/analytics', icon: BarChart3 },
];

const ADVANCED_LINKS = [
  { label: 'Client Alignment', to: '/alignment', icon: Users },
  { label: 'Scope Intelligence', to: '/scope-intelligence', icon: Flame },
  { label: 'Scope Changes', to: '/scope-changes', icon: GitCompare },
  { label: 'Statement of Work', to: '/sow', icon: FileSignature },
];

const SECONDARY_LINKS = [
  { label: 'Profile & Settings', to: '/workspace/settings', icon: Settings },
  { label: 'Product Overview', to: '/about', icon: Info },
  { label: 'Landing Page', to: '/', icon: LayoutDashboard },
];

export function Sidebar({ isOpen, onClose }) {
  const { user, isDemoSession, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const displayName = user?.name || 'BriefReady User';
  const displayEmail = user?.email || 'Authenticated Session';
  const initials = displayName
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleLogout = async () => {
    await logout();
    onClose?.();
    showToast('You have been signed out.', 'info');
    navigate('/signin', { replace: true });
  };

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 shrink-0 flex-col border-r border-white/[0.08] bg-[#080d1d]/95 backdrop-blur-2xl transition-transform duration-300 ease-out lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Top Brand */}
        <div className="flex h-16 shrink-0 items-center justify-between border-b border-white/[0.06] px-5">
          <Link to="/" onClick={onClose}>
            <Logo showTagline size="sm" />
          </Link>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/[0.06] hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Navigation Groups */}
        <div className="flex flex-1 flex-col justify-between overflow-y-auto px-3 py-5 lg:overflow-visible">
          <div className="space-y-6">
            <div>
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
                Workspace
              </p>
              <nav className="space-y-1">
                {WORKSPACE_LINKS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.end}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                          isActive
                            ? 'bg-gradient-to-r from-cyan-500/15 to-indigo-500/10 text-cyan-200 border border-cyan-400/25 shadow-sm'
                            : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100 border border-transparent'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0 transition-transform duration-200 group-hover:scale-105" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
              </nav>
            </div>

            <div>
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
                Advanced Intelligence
              </p>
              <nav className="space-y-1">
                {ADVANCED_LINKS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                          isActive
                            ? 'bg-gradient-to-r from-cyan-500/15 to-indigo-500/10 text-cyan-200 border border-cyan-400/25 shadow-sm'
                            : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100 border border-transparent'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0 transition-transform duration-200 group-hover:scale-105" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
              </nav>
            </div>

            <div>
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
                Platform
              </p>
              <nav className="space-y-1">
                {SECONDARY_LINKS.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === '/'}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                          isActive
                            ? 'bg-gradient-to-r from-cyan-500/15 to-indigo-500/10 text-cyan-200 border border-cyan-400/25 shadow-sm'
                            : 'text-slate-400 hover:bg-white/[0.05] hover:text-slate-100 border border-transparent'
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
              </nav>
            </div>
          </div>

          {/* Bottom User / Settings Card */}
          <div className="border-t border-white/[0.06] pt-4">
            <Link
              to="/workspace/settings"
              onClick={onClose}
              className="mb-3 block rounded-xl border border-white/[0.06] bg-white/[0.03] p-3 transition-colors hover:border-cyan-400/30 hover:bg-white/[0.06]"
            >
              <div className="flex items-center gap-2.5">
                {user?.avatar_url ? (
                  <img
                    src={user.avatar_url}
                    alt={displayName}
                    className="h-8 w-8 shrink-0 rounded-full object-cover ring-1 ring-white/15"
                  />
                ) : (
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-cyan-400 to-indigo-500 text-xs font-bold text-slate-950">
                    {initials || 'BR'}
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-semibold text-white">{displayName}</p>
                  <p className="truncate text-[11px] text-slate-400">
                    {isDemoSession ? 'Judge Demo Account' : displayEmail}
                  </p>
                </div>
              </div>
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full cursor-pointer items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium text-slate-400 transition-colors hover:bg-white/[0.05] hover:text-slate-200"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}
