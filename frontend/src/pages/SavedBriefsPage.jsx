import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, FileText } from 'lucide-react';
import { PageHeader, GlassCard, StatusBadge, Badge, Button } from '../components/ui';
import { MOCK_SAVED_BRIEFS } from '../data/mockBriefs';

export function SavedBriefsPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Repository"
        title="Saved Project Briefs"
        description="Review recent client request analyses, clarity scores, and open clarification items."
        actions={
          <Link to="/workspace">
            <Button variant="primary" size="sm" rightIcon={ArrowRight} className="group">
              Create New Brief
            </Button>
          </Link>
        }
      />

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {MOCK_SAVED_BRIEFS.map((brief) => {
          const confirmed = brief.requirements.filter((r) => r.status === 'confirmed').length;
          const unclear = brief.requirements.filter((r) => r.status === 'unclear').length;
          const missing = brief.requirements.filter((r) => r.status === 'missing').length;

          return (
            <GlassCard key={brief.id} interactive className="flex flex-col justify-between space-y-5">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-cyan-400/20 bg-cyan-400/10 text-cyan-300">
                    <FileText className="h-4 w-4" />
                  </div>
                  <Badge variant={brief.clarityScore >= 75 ? 'emerald' : brief.clarityScore >= 60 ? 'amber' : 'rose'}>
                    {brief.clarityScore}% Clarity
                  </Badge>
                </div>

                <div>
                  <h3 className="text-base font-semibold text-white">{brief.title}</h3>
                  <p className="text-xs text-slate-400">
                    {brief.client} • {brief.channel}
                  </p>
                </div>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  <StatusBadge status="confirmed" count={confirmed} showIcon={false} />
                  <StatusBadge status="unclear" count={unclear} showIcon={false} />
                  <StatusBadge status="missing" count={missing} showIcon={false} />
                </div>
              </div>

              <div className="border-t border-white/[0.06] pt-3 flex items-center justify-between text-xs text-slate-400">
                <span>{brief.questions.length} open client questions</span>
                <Link
                  to="/workspace"
                  className="font-medium text-cyan-300 hover:text-cyan-200 transition-colors"
                >
                  Open →
                </Link>
              </div>
            </GlassCard>
          );
        })}
      </div>
    </div>
  );
}
