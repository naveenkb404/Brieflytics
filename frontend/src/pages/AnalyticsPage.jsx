import React, { useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
} from 'recharts';
import { PageHeader, GlassCard, StatusBadge, Badge, Button } from '../components/ui';
import { useBrief } from '../context/BriefContext';

export function AnalyticsPage() {
  const { activeProject, analysis, projects, deliverables, questions } = useBrief();

  const stats = useMemo(() => {
    const reqs = analysis?.requirements || [];
    const total = reqs.length;
    const confirmed = reqs.filter((r) => r.status === 'confirmed').length;
    const unclear = reqs.filter((r) => r.status === 'unclear').length;
    const missing = reqs.filter((r) => r.status === 'missing').length;

    const pct = (n) => (total > 0 ? Math.round((n / total) * 100) : 0);

    return {
      total,
      confirmed,
      unclear,
      missing,
      confirmedPct: pct(confirmed),
      unclearPct: pct(unclear),
      missingPct: pct(missing),
      chartData: [
        { name: 'Confirmed', count: confirmed, color: '#34d399' },
        { name: 'Unclear', count: unclear, color: '#fbbf24' },
        { name: 'Missing', count: missing, color: '#fb7185' },
      ],
    };
  }, [analysis]);

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow={activeProject?.project_name || 'Clarity Telemetry'}
        title="Requirement Clarity Analytics"
        description="Live classification breakdown derived from your PostgreSQL project requirements."
        actions={<Badge variant="cyan">{projects.length} Project(s)</Badge>}
      />

      {!analysis ? (
        <GlassCard className="space-y-4 py-10 text-center">
          <h2 className="text-lg font-semibold text-white">No Analysis Data Yet</h2>
          <p className="text-sm text-slate-400">
            Analyze a project request in the Brief Builder to inspect requirement clarity telemetry.
          </p>
          <Link to="/workspace" className="inline-block">
            <Button variant="primary">Create New Brief</Button>
          </Link>
        </GlassCard>
      ) : (
        <>
          <div className="grid gap-5 sm:grid-cols-3">
            <GlassCard className="space-y-2">
              <StatusBadge status="confirmed" />
              <p className="text-3xl font-bold text-white">{stats.confirmedPct}%</p>
              <p className="text-xs text-slate-400">
                {stats.confirmed} of {stats.total} requirements confirmed
              </p>
            </GlassCard>
            <GlassCard className="space-y-2">
              <StatusBadge status="unclear" />
              <p className="text-3xl font-bold text-white">{stats.unclearPct}%</p>
              <p className="text-xs text-slate-400">
                {stats.unclear} ambiguous items flagged
              </p>
            </GlassCard>
            <GlassCard className="space-y-2">
              <StatusBadge status="missing" />
              <p className="text-3xl font-bold text-white">{stats.missingPct}%</p>
              <p className="text-xs text-slate-400">
                {stats.missing} missing critical decisions
              </p>
            </GlassCard>
          </div>

          <GlassCard className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-white">
                  Active Project Requirement Distribution
                </h2>
                <p className="text-xs text-slate-400">
                  {deliverables.length} checklist items • {questions.length} client questions
                </p>
              </div>
            </div>

            <div className="h-72 w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.chartData} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgba(10, 16, 34, 0.92)',
                      borderColor: 'rgba(255, 255, 255, 0.12)',
                      borderRadius: '12px',
                      color: '#f1f5f9',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="count" name="Requirements" radius={[8, 8, 0, 0]}>
                    {stats.chartData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </GlassCard>
        </>
      )}
    </div>
  );
}
