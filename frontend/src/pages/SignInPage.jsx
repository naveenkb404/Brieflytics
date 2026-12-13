import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Mail, Lock, User, ArrowRight, Trophy, Loader2, AlertCircle } from 'lucide-react';
import { GlassCard, Input, Button, Logo, Badge } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

const OAUTH_ERROR_MESSAGES = {
  account_exists_use_password:
    'An account with this email already exists. Please sign in with your existing email and password.',
  google_access_denied: 'Google sign-in was cancelled.',
  google_email_unverified:
    'Your Google account email address must be verified before signing in.',
  oauth_state_expired: 'Google sign-in session expired. Please try again.',
  google_auth_failed: 'Google sign-in failed. Please try again.',
};

export function SignInPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated, login, register, demoLogin } = useAuth();
  const { showToast } = useToast();

  const [mode, setMode] = useState('login'); // 'login' | 'register'
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(() => {
    const params = new URLSearchParams(location.search);
    const code = params.get('error');
    return code ? OAUTH_ERROR_MESSAGES[code] || OAUTH_ERROR_MESSAGES.google_auth_failed : '';
  });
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

  const handleGoogleLogin = () => {
    if (submitting || demoLoading) return;
    setError('');
    const params = new URLSearchParams({ next: destination });
    window.location.assign(`/api/v1/auth/google/login?${params.toString()}`);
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

        {/* Continue with Google */}
        <div className="space-y-3">
          <div className="relative flex items-center justify-center">
            <span className="h-px w-full bg-white/[0.08]" />
            <span className="px-3 text-[11px] uppercase tracking-wider text-slate-400">
              or
            </span>
            <span className="h-px w-full bg-white/[0.08]" />
          </div>

          <button
            type="button"
            onClick={handleGoogleLogin}
            disabled={submitting || demoLoading}
            className="flex w-full cursor-pointer items-center justify-center gap-2.5 rounded-xl border border-white/15 bg-white/[0.04] px-5 py-3 text-sm font-medium text-slate-100 transition-all duration-200 hover:border-white/25 hover:bg-white/[0.08] disabled:pointer-events-none disabled:opacity-60"
          >
            <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
              <path
                fill="#EA4335"
                d="M12 10.2v3.9h5.5c-.2 1.2-.9 2.3-2 3l3.2 2.5c1.9-1.7 3-4.3 3-7.4 0-.7-.1-1.4-.2-2H12z"
              />
              <path
                fill="#34A853"
                d="M12 22c2.7 0 5-.9 6.7-2.4l-3.2-2.5c-.9.6-2.1 1-3.5 1-2.7 0-5-1.8-5.8-4.3l-3.3 2.5C4.5 19.8 8 22 12 22z"
              />
              <path
                fill="#4A90E2"
                d="M6.2 13.8c-.2-.6-.3-1.2-.3-1.8s.1-1.2.3-1.8L2.9 7.7C2.3 9 2 10.5 2 12s.3 3 .9 4.3l3.3-2.5z"
              />
              <path
                fill="#FBBC05"
                d="M12 5.9c1.5 0 2.8.5 3.9 1.5l2.9-2.9C17 2.9 14.7 2 12 2 8 2 4.5 4.2 2.9 7.7l3.3 2.5c.8-2.5 3.1-4.3 5.8-4.3z"
              />
            </svg>
            <span>Continue with Google</span>
          </button>
        </div>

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
