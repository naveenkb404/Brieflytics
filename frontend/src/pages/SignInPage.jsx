import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Mail, Lock, User, ArrowRight, Trophy, Loader2, AlertCircle } from 'lucide-react';
import { GlassCard, Input, Button, Logo, Badge } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export function SignInPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, login, register, demoLogin } = useAuth();
  const { showToast } = useToast();

  const [mode, setMode] = useState('login'); // 'login' | 'register'
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const destination =
    (location.state?.from?.pathname || '/workspace') +
    (location.state?.from?.search || '');

  useEffect(() => {
    if (isAuthenticated) {
      navigate(destination, { replace: true });
    }
  }, [isAuthenticated, navigate, destination]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submitting || demoLoading) return;
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'register') {
        await register(name.trim(), email.trim(), password);
        showToast('Account created and signed in!', 'success');
      } else {
        await login(email.trim(), password);
        showToast('Signed in successfully!', 'success');
      }
      navigate(destination, { replace: true });
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleJudgeDemo = async () => {
    if (submitting || demoLoading) return;
    setError('');
    setDemoLoading(true);
    try {
      await demoLogin();
      showToast('Welcome to BriefReady Demo!', 'success');
      navigate(destination, { replace: true });
    } catch (err) {
      setError(
        err.message ||
          'Demo account is currently unavailable. Please verify backend configuration.'
      );
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-14rem)] max-w-md items-center px-4 py-16">
      <GlassCard padding="lg" className="w-full space-y-6">
        <div className="space-y-3 text-center">
          <div className="flex justify-center">
            <Logo showTagline size="lg" />
          </div>
          <div className="flex justify-center">
            <Badge variant="cyan">Workspace Access</Badge>
          </div>
          <h1 className="text-xl font-bold text-white">
            {mode === 'register' ? 'Create your BriefReady account' : 'Sign in to your workspace'}
          </h1>
          <p className="text-sm text-slate-400">
            Access your saved briefs, requirement analyses, and deliverables checklists.
          </p>
        </div>

        {/* Mode Switcher */}
        <div className="grid grid-cols-2 rounded-xl border border-white/10 bg-white/[0.03] p-1">
          <button
            type="button"
            onClick={() => {
              setMode('login');
              setError('');
            }}
            className={`cursor-pointer rounded-lg py-1.5 text-xs font-medium transition-all ${
              mode === 'login'
                ? 'bg-cyan-400/20 text-cyan-200 border border-cyan-400/35'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('register');
              setError('');
            }}
            className={`cursor-pointer rounded-lg py-1.5 text-xs font-medium transition-all ${
              mode === 'register'
                ? 'bg-cyan-400/20 text-cyan-200 border border-cyan-400/35'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            Create Account
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-200"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === 'register' && (
            <Input
              label="Full Name"
              type="text"
              icon={User}
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Alex Lin"
              disabled={submitting || demoLoading}
              minLength={2}
              required
            />
          )}
          <Input
            label="Work Email"
            type="email"
            icon={Mail}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@company.com"
            disabled={submitting || demoLoading}
            required
          />
          <Input
            label="Password"
            type="password"
            icon={Lock}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={mode === 'register' ? 'Minimum 8 characters' : 'Enter your password'}
            disabled={submitting || demoLoading}
            minLength={mode === 'register' ? 8 : 1}
            required
          />

          <Button
            type="submit"
            variant="primary"
            size="lg"
            disabled={submitting || demoLoading}
            icon={submitting ? Loader2 : undefined}
            rightIcon={!submitting ? ArrowRight : undefined}
            className={`group w-full ${submitting ? '[&_svg:first-child]:animate-spin' : ''}`}
          >
            {submitting
              ? mode === 'register'
                ? 'Creating Account...'
                : 'Signing In...'
              : mode === 'register'
              ? 'Create Account & Enter'
              : 'Continue to Workspace'}
          </Button>
        </form>

        {/* Judge Demo Divider & Button */}
        <div className="space-y-3 border-t border-white/[0.08] pt-5">
          <button
            type="button"
            onClick={handleJudgeDemo}
            disabled={submitting || demoLoading}
            className="group relative flex w-full cursor-pointer items-center justify-center gap-2.5 overflow-hidden rounded-xl border border-cyan-400/40 bg-gradient-to-r from-cyan-500/20 via-sky-500/20 to-blue-600/25 px-5 py-3.5 text-sm font-semibold text-white shadow-[0_8px_24px_-8px_rgba(34,211,238,0.4)] backdrop-blur-md transition-all duration-300 ease-out hover:-translate-y-0.5 hover:border-cyan-300/70 hover:from-cyan-500/30 hover:via-sky-500/30 hover:to-blue-600/35 hover:shadow-[0_14px_30px_-8px_rgba(34,211,238,0.55)] active:translate-y-0 active:scale-[0.99] disabled:pointer-events-none disabled:opacity-60"
          >
            <span className="pointer-events-none absolute inset-0 -translate-x-full bg-gradient-to-r from-transparent via-white/15 to-transparent transition-transform duration-700 group-hover:translate-x-full" />
            {demoLoading ? (
              <Loader2 className="h-4 w-4 animate-spin text-cyan-300" />
            ) : (
              <Trophy className="h-4 w-4 text-amber-300 transition-transform duration-300 group-hover:scale-110" />
            )}
            <span className="relative">
              {demoLoading ? 'Signing in to Judge Demo...' : '🏆 Try Judge Demo'}
            </span>
          </button>

          <p className="text-center text-xs text-slate-400">
            Explore BriefReady instantly with our preconfigured demo account.
          </p>
        </div>
      </GlassCard>
    </div>
  );
}
