import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { apiFetch } from '../lib/api';
import { useAuth } from './AuthContext';

export const FITNESS_SAMPLE_REQUEST =
  'Build a modern website for our fitness studio. We need a homepage, membership plans, trainer profiles and a contact page. The website should be mobile-friendly. We will provide the logo, but we need help with the website content. We want it completed as quickly as possible.';

const EMPTY_BRIEF_DOC = {
  id: null,
  projectOverview: '',
  projectObjectives: '',
  confirmedDeliverables: '',
  featuresAndRequirements: '',
  contentResponsibilities: '',
  technicalConstraints: '',
  timeline: '',
  scopeBoundaries: '',
  definitionOfDone: '',
  unresolvedDecisions: '',
};

const BriefContext = createContext(null);

function mapRequirement(req) {
  return {
    id: req.id,
    status: (req.classification || 'UNCLEAR').toLowerCase(),
    title: req.title,
    description: req.description || '',
    category: req.category,
    sourcePhrase: req.source_excerpt,
    explanation: req.explanation || '',
    priority: (req.priority || 'medium').toLowerCase(),
    isResolved: Boolean(req.is_resolved),
    resolutionValue:
      req.classification === 'CONFIRMED' ? 'Confirmed in request' : 'To be confirmed',
  };
}

function mapBriefDoc(brief) {
  if (!brief) return EMPTY_BRIEF_DOC;
  return {
    id: brief.id,
    projectOverview: brief.project_overview || '',
    projectObjectives: brief.objectives || '',
    confirmedDeliverables: brief.deliverables || '',
    featuresAndRequirements: brief.deliverables || '',
    contentResponsibilities: brief.responsibilities || '',
    technicalConstraints: brief.technical_constraints || '',
    timeline: brief.timeline || '',
    scopeBoundaries: brief.scope_boundaries || '',
    definitionOfDone: brief.definition_of_done || '',
    unresolvedDecisions: brief.unresolved_decisions || '',
  };
}

function mapChecklistItem(item) {
  return {
    id: item.id,
    label: item.title,
    description: item.description || '',
    done: Boolean(item.is_completed),
    unresolved: !item.is_confirmed,
  };
}

function mapQuestion(q) {
  const rawPrio = (q.priority || 'MEDIUM').toUpperCase();
  const priority =
    rawPrio === 'HIGH' ? 'High' : rawPrio === 'LOW' ? 'Low' : 'Medium';
  return {
    id: q.id,
    priority,
    question: q.question,
    why: q.reason || 'Clarification required before commitment.',
    relatedRequirement: q.related_requirement_id
      ? `Requirement ${String(q.related_requirement_id).slice(0, 8)}`
      : 'Scope Clarification',
    resolved: Boolean(q.is_resolved),
  };
}

export function BriefProvider({ children }) {
  const { isAuthenticated } = useAuth();

  const [projects, setProjects] = useState([]);
  const [activeProject, setActiveProject] = useState(null);
  const [activeSubmission, setActiveSubmission] = useState(null);
  const [requestText, setRequestText] = useState('');
  const [analysis, setAnalysis] = useState(null);
  const [briefDoc, setBriefDoc] = useState(EMPTY_BRIEF_DOC);
  const [deliverables, setDeliverables] = useState([]);
  const [questions, setQuestions] = useState([]);
  const [workspaceLoading, setWorkspaceLoading] = useState(false);
  const loadSeqRef = useRef(0);

  const clearWorkspaceState = useCallback(() => {
    setProjects([]);
    setActiveProject(null);
    setActiveSubmission(null);
    setRequestText('');
    setAnalysis(null);
    setBriefDoc(EMPTY_BRIEF_DOC);
    setDeliverables([]);
    setQuestions([]);
  }, []);

  const loadProjectWorkspace = useCallback(async (projectId) => {
    if (!projectId) return;
    const seq = ++loadSeqRef.current;
    setWorkspaceLoading(true);
    try {
      const project = await apiFetch(`/api/v1/projects/${projectId}`);
      if (seq !== loadSeqRef.current) return;
      setActiveProject(project);

      const subRes = await apiFetch(
        `/api/v1/submissions?project_id=${projectId}&skip=0&limit=1`
      );
      if (seq !== loadSeqRef.current) return;
      const latestSub = subRes?.items?.[0] || null;
      setActiveSubmission(latestSub);
      setRequestText(latestSub?.original_request || '');

      let loadedAnalysis = null;
      let loadedReqs = [];
      let loadedQuestions = [];

      if (latestSub) {
        try {
          loadedAnalysis = await apiFetch(
            `/api/v1/submissions/${latestSub.id}/analysis`
          );
          const reqRes = await apiFetch(
            `/api/v1/analysis/${loadedAnalysis.id}/requirements?skip=0&limit=100`
          );
          loadedReqs = (reqRes?.items || []).map(mapRequirement);

          const qRes = await apiFetch(
            `/api/v1/analysis/${loadedAnalysis.id}/questions?skip=0&limit=100`
          );
          loadedQuestions = (qRes?.items || []).map(mapQuestion);
        } catch (err) {
          if (err.status !== 404) throw err;
        }
      }

      if (seq !== loadSeqRef.current) return;
      setAnalysis(
        loadedAnalysis
          ? {
              id: loadedAnalysis.id,
              status: latestSub?.analysis_status || 'COMPLETED',
              analyzedAt: new Date(loadedAnalysis.created_at).toLocaleTimeString([], {
                hour: '2-digit',
                minute: '2-digit',
              }),
              originalRequest: latestSub?.original_request || '',
              summary: loadedAnalysis.analysis_summary || '',
              requirements: loadedReqs,
            }
          : null
      );
      setQuestions(loadedQuestions);

      try {
        const brief = await apiFetch(`/api/v1/projects/${projectId}/brief`);
        if (seq !== loadSeqRef.current) return;
        setBriefDoc(mapBriefDoc(brief));
        const clRes = await apiFetch(
          `/api/v1/briefs/${brief.id}/checklist?skip=0&limit=100`
        );
        if (seq !== loadSeqRef.current) return;
        setDeliverables((clRes?.items || []).map(mapChecklistItem));
      } catch (err) {
        if (seq !== loadSeqRef.current) return;
        if (err.status === 404) {
          setBriefDoc(EMPTY_BRIEF_DOC);
          setDeliverables([]);
        } else {
          throw err;
        }
      }
    } finally {
      if (seq === loadSeqRef.current) {
        setWorkspaceLoading(false);
      }
    }
  }, []);

  const refreshProjects = useCallback(async () => {
    if (!isAuthenticated) {
      clearWorkspaceState();
      return [];
    }
    const res = await apiFetch('/api/v1/projects?skip=0&limit=50');
    const items = res?.items || [];
    setProjects(items);
    if (items.length > 0 && !activeProject) {
      await loadProjectWorkspace(items[0].id);
    }
    return items;
  }, [isAuthenticated, activeProject, clearWorkspaceState, loadProjectWorkspace]);

  useEffect(() => {
    if (!isAuthenticated) {
      clearWorkspaceState();
      return;
    }
    refreshProjects().catch(() => {
      // Handled by individual pages
    });
  }, [isAuthenticated]); // eslint-disable-line react-hooks/exhaustive-deps

  const submitAndAnalyze = async (projectName, rawText) => {
    const cleanName = (projectName || '').trim() || 'Untitled Project Brief';

    // 1. Create project owned by authenticated user
    const project = await apiFetch('/api/v1/projects', {
      method: 'POST',
      body: {
        project_name: cleanName,
        description: rawText.slice(0, 240),
        status: 'active',
      },
    });
    setActiveProject(project);
    setProjects((prev) => [project, ...prev]);

    // 2. Create submission preserving original request verbatim
    const submission = await apiFetch('/api/v1/submissions', {
      method: 'POST',
      body: {
        project_id: project.id,
        original_request: rawText,
      },
    });
    setActiveSubmission(submission);
    setRequestText(submission.original_request);

    // 3. Run real AI analysis (never fabricate results on failure)
    const runRes = await apiFetch(`/api/v1/submissions/${submission.id}/analyze`, {
      method: 'POST',
    });

    const mappedReqs = (runRes.requirements || []).map(mapRequirement);
    setAnalysis({
      id: runRes.analysis.id,
      status: 'COMPLETED',
      analyzedAt: new Date(runRes.analysis.created_at).toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
      }),
      originalRequest: submission.original_request,
      summary: runRes.analysis.analysis_summary || '',
      requirements: mappedReqs,
    });

    // 4. Generate persisted brief, checklist, and prioritized client questions
    const genRes = await apiFetch(
      `/api/v1/analysis/${runRes.analysis.id}/generate-brief`,
      { method: 'POST' }
    );
    setBriefDoc(mapBriefDoc(genRes.brief));
    setDeliverables((genRes.checklist_items || []).map(mapChecklistItem));
    setQuestions((genRes.client_questions || []).map(mapQuestion));

    return { project, submission, analysis: runRes.analysis };
  };

  const updateRequirement = async (id, updates) => {
    const payload = {};
    if (updates.title !== undefined) payload.title = updates.title;
    if (updates.explanation !== undefined) payload.explanation = updates.explanation;
    if (updates.status !== undefined) {
      payload.classification = updates.status.toUpperCase();
    }
    if (updates.isResolved !== undefined) payload.is_resolved = updates.isResolved;

    const updated = await apiFetch(`/api/v1/requirements/${id}`, {
      method: 'PATCH',
      body: payload,
    });
    const mapped = mapRequirement(updated);
    setAnalysis((prev) =>
      prev
        ? {
            ...prev,
            requirements: prev.requirements.map((r) => (r.id === id ? mapped : r)),
          }
        : prev
    );
    return mapped;
  };

  const saveBrief = async (draft) => {
    if (!briefDoc?.id) {
      throw new Error('No persisted project brief found. Analyze a request first.');
    }
    const updated = await apiFetch(`/api/v1/briefs/${briefDoc.id}`, {
      method: 'PATCH',
      body: {
        project_overview: draft.projectOverview,
        objectives: draft.projectObjectives,
        deliverables: draft.confirmedDeliverables,
        responsibilities: draft.contentResponsibilities,
        technical_constraints: draft.technicalConstraints,
        timeline: draft.timeline,
        scope_boundaries: draft.scopeBoundaries,
        definition_of_done: draft.definitionOfDone,
        unresolved_decisions: draft.unresolvedDecisions,
      },
    });
    const mapped = mapBriefDoc(updated);
    setBriefDoc(mapped);
    return mapped;
  };

  const addDeliverable = async (title) => {
    if (!briefDoc?.id) {
      throw new Error('No persisted project brief found.');
    }
    const trimmed = (title || '').trim();
    if (!trimmed) {
      throw new Error('Deliverable title cannot be empty.');
    }
    const isUnresolved = /to be confirmed/i.test(trimmed);
    const created = await apiFetch(`/api/v1/briefs/${briefDoc.id}/checklist`, {
      method: 'POST',
      body: {
        title: trimmed,
        is_completed: false,
        is_confirmed: !isUnresolved,
      },
    });
    const mapped = mapChecklistItem(created);
    setDeliverables((prev) => [...prev, mapped]);
    return mapped;
  };

  const toggleDeliverable = async (id) => {
    const target = deliverables.find((d) => d.id === id);
    if (!target) return;
    const updated = await apiFetch(`/api/v1/checklist/${id}`, {
      method: 'PATCH',
      body: { is_completed: !target.done },
    });
    const mapped = mapChecklistItem(updated);
    setDeliverables((prev) => prev.map((d) => (d.id === id ? mapped : d)));
  };

  const editDeliverable = async (id, title) => {
    const trimmed = (title || '').trim();
    if (!trimmed) {
      throw new Error('Deliverable title cannot be empty.');
    }
    const isUnresolved = /to be confirmed/i.test(trimmed);
    const updated = await apiFetch(`/api/v1/checklist/${id}`, {
      method: 'PATCH',
      body: { title: trimmed, is_confirmed: !isUnresolved },
    });
    const mapped = mapChecklistItem(updated);
    setDeliverables((prev) => prev.map((d) => (d.id === id ? mapped : d)));
  };

  const deleteDeliverable = async (id) => {
    await apiFetch(`/api/v1/checklist/${id}`, { method: 'DELETE' });
    setDeliverables((prev) => prev.filter((d) => d.id !== id));
  };

  const updateQuestion = async (id, updates) => {
    const payload = {};
    if (updates.question !== undefined) payload.question = updates.question;
    if (updates.why !== undefined) payload.reason = updates.why;
    if (updates.priority !== undefined) payload.priority = updates.priority.toUpperCase();
    if (updates.resolved !== undefined) payload.is_resolved = updates.resolved;

    const updated = await apiFetch(`/api/v1/questions/${id}`, {
      method: 'PATCH',
      body: payload,
    });
    const mapped = mapQuestion(updated);
    setQuestions((prev) => prev.map((q) => (q.id === id ? mapped : q)));
  };

  const toggleQuestionResolved = async (id) => {
    const target = questions.find((q) => q.id === id);
    if (!target) return;
    if (!target.resolved) {
      const updated = await apiFetch(`/api/v1/questions/${id}/resolve`, {
        method: 'POST',
      });
      const mapped = mapQuestion(updated);
      setQuestions((prev) => prev.map((q) => (q.id === id ? mapped : q)));
    } else {
      await updateQuestion(id, { resolved: false });
    }
  };

  return (
    <BriefContext.Provider
      value={{
        projects,
        activeProject,
        activeSubmission,
        requestText,
        setRequestText,
        analysis,
        briefDoc,
        deliverables,
        questions,
        workspaceLoading,
        refreshProjects,
        loadProjectWorkspace,
        submitAndAnalyze,
        updateRequirement,
        saveBrief,
        addDeliverable,
        toggleDeliverable,
        editDeliverable,
        deleteDeliverable,
        updateQuestion,
        toggleQuestionResolved,
      }}
    >
      {children}
    </BriefContext.Provider>
  );
}

export function useBrief() {
  const ctx = useContext(BriefContext);
  if (!ctx) {
    throw new Error('useBrief must be used within a BriefProvider');
  }
  return ctx;
}
