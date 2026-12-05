import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Mail, Lock, ArrowRight } from 'lucide-react';
import { GlassCard, Input, Button, Logo, Badge } from '../components/ui';

export function SignInPage() {
  const navigate = useNavigate();
  const [email, setEmail] = useState('alex@brieflytics.io');
  const [password, setPassword] = useState('••••••••••••');

  const handleSubmit = (e) => {
    e.preventDefault();
    navigate('/workspace');
  };

  return (
    <div className="mx-auto flex min-h-[calc(100vh-14rem)] max-w-md items-center px-4 py-16">
      <GlassCard padding="lg" className="w-full space-y-6">
        <div className="space-y-3 text-center">
          <div className="flex justify-center">
            <Logo showTagline size="lg" />
          </div>
          <div className="flex justify-center">
            <Badge variant="cyan">Frontend Demo Access</Badge>
          </div>
          <h1 className="text-xl font-bold text-white">Sign in to your workspace</h1>
          <p className="text-sm text-slate-400">
            Access your saved briefs, requirement analyses, and deliverables checklists.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Work Email"
            type="email"
            icon={Mail}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@company.com"
            required
          />
          <Input
            label="Password"
            type="password"
            icon={Lock}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            required
          />

          <Button
            type="submit"
            variant="primary"
            size="lg"
            rightIcon={ArrowRight}
            className="group w-full"
          >
            Continue to Workspace
          </Button>
        </form>

        <p className="text-center text-xs text-slate-500">
          Frontend-only preview mode. No external authentication is required.
        </p>
      </GlassCard>
    </div>
  );
}
