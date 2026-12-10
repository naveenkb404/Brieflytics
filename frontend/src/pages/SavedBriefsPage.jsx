import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, FileText, Loader2, FolderOpen } from 'lucide-react';
import { PageHeader, GlassCard, Badge, Button } from '../components/ui';
import { useBrief } from '../context/BriefContext';
import { useToast } from '../context/ToastContext';

export function SavedBriefsPage() {
  const navigate = useNavigate();
  const { projects, refreshProjects, loadProjectWorkspace } = useBrief();
  const { showToast } = useToast();
  const [loading, setLoading] = useState(true);
  const [openingId, setOpeningId] = useState(null);

  useEffect(() => {
    let active = true;
    refreshProjects()
      .catch((err) => {
        if (active) showToast(err.message || 'Failed to load projects.', 'warning');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleOpenProject = async (projectId) => {
    setOpeningId(projectId);
    try {
      await loadProjectWorkspace(projectId);
      navigate(`/analysis?projectId=${projectId}`);
    } catch (err) {
      showToast(err.message || 'Failed to open project.', 'warning');
    } finally {
      setOpeningId(null);
    }
  };

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Repository"
        title="Saved Project Briefs"
        description="Review your PostgreSQL-backed project history, open saved analyses, and continue editing project briefs."
        actions={
          <Link to="/workspace">
            <Button variant="primary" size="sm" rightIcon={ArrowRight} className="group">
              Create New Brief
            </Button>
          </Link>
        }
      />

      {loading ? (
        <GlassCard className="flex items-center gap-3 text-sm text-slate-300">
          <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
          <span>Loading your saved projects from PostgreSQL...</span>
        </GlassCard>
      ) : projects.length === 0 ? (
        <GlassCard className="space-y-4 py-12 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl border border-cyan-400/20 bg-cyan-400/10 text-cyan-300">
            <FolderOpen className="h-6 w-6" />
          </div>
          <h2 className="text-lg font-semibold text-white">No Saved Projects Yet</h2>
          <p className="mx-auto max-w-md text-sm text-slate-400">
            Submit your first client request in the Brief Builder to run AI analysis and save your project brief to PostgreSQL.
          </p>
          <Link to="/workspace" className="inline-block">
            <Button variant="primary" rightIcon={ArrowRight} className="group">
              Create Your First Brief
            </Button>
          </Link>
        </GlassCard>
      ) : (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {projects.map((proj) => (
            <GlassCard key={proj.id} interactive className="flex flex-col justify-between space-y-4">
              <div className="space-y-2.5">
                <div className="flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-cyan-400/20 bg-cyan-400/10 text-cyan-300">
                    <FileText className="h-4 w-4" />
                  </div>
                  <Badge variant="cyan">{proj.status}</Badge>
                </div>
                <h3 className="text-base font-semibold text-white">{proj.project_name}</h3>
                <p className="line-clamp-2 text-xs text-slate-400">
                  {proj.description || 'Structured brief workspace saved in PostgreSQL.'}
                </p>
              </div>
              <div className="flex items-center justify-between border-t border-white/[0.06] pt-3 text-xs text-slate-400">
                <span>Updated {new Date(proj.updated_at).toLocaleDateString()}</span>
                <button
                  type="button"
                  onClick={() => handleOpenProject(proj.id)}
                  disabled={openingId === proj.id}
                  className="cursor-pointer font-medium text-cyan-300 transition-colors hover:text-cyan-200 disabled:opacity-50"
                >
                  {openingId === proj.id ? 'Opening...' : 'Open →'}
                </button>
              </div>
            </GlassCard>
          ))}
        </div>
      )}
    </div>
  );
}
