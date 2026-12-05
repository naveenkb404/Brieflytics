import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { PageHeader, GlassCard, StatusBadge, Badge } from '../components/ui';
import { ANALYTICS_TREND_DATA } from '../data/mockBriefs';

export function AnalyticsPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Clarity Telemetry"
        title="Requirement Clarity Analytics"
        description="Track how client brief clarity improves over time as your team catches missing scope earlier."
        actions={<Badge variant="cyan">Recharts Foundation</Badge>}
      />

      <div className="grid gap-5 sm:grid-cols-3">
        <GlassCard className="space-y-2">
          <StatusBadge status="confirmed" />
          <p className="text-3xl font-bold text-white">86%</p>
          <p className="text-xs text-slate-400">Confirmed scope rate in latest cycle</p>
        </GlassCard>
        <GlassCard className="space-y-2">
          <StatusBadge status="unclear" />
          <p className="text-3xl font-bold text-white">10%</p>
          <p className="text-xs text-slate-400">Ambiguous items flagged before kickoff</p>
        </GlassCard>
        <GlassCard className="space-y-2">
          <StatusBadge status="missing" />
          <p className="text-3xl font-bold text-white">4%</p>
          <p className="text-xs text-slate-400">Missing critical decisions at handoff</p>
        </GlassCard>
      </div>

      <GlassCard className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-white">
              6-Month Requirement Classification Trend
            </h2>
            <p className="text-xs text-slate-400">
              Percentage of requirements classified as Confirmed, Unclear, or Missing
            </p>
          </div>
        </div>

        <div className="h-80 w-full pt-2">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={ANALYTICS_TREND_DATA} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
              <defs>
                <linearGradient id="confirmedGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.35} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="unclearGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="missingGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#f43f5e" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#f43f5e" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
              <XAxis dataKey="month" stroke="#94a3b8" fontSize={12} tickLine={false} />
              <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} unit="%" />
              <Tooltip
                contentStyle={{
                  backgroundColor: 'rgba(10, 16, 34, 0.92)',
                  borderColor: 'rgba(255, 255, 255, 0.12)',
                  borderRadius: '12px',
                  color: '#f1f5f9',
                  fontSize: '12px',
                }}
              />
              <Area
                type="monotone"
                dataKey="confirmed"
                name="Confirmed"
                stroke="#34d399"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#confirmedGrad)"
              />
              <Area
                type="monotone"
                dataKey="unclear"
                name="Unclear"
                stroke="#fbbf24"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#unclearGrad)"
              />
              <Area
                type="monotone"
                dataKey="missing"
                name="Missing"
                stroke="#fb7185"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#missingGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </GlassCard>
    </div>
  );
}
