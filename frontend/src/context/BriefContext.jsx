import React, { createContext, useContext, useState, useEffect } from 'react';

export const FITNESS_SAMPLE_REQUEST =
  'Build a modern website for our fitness studio. We need a homepage, membership plans, trainer profiles and a contact page. The website should be mobile-friendly. We will provide the logo, but we need help with the website content. We want it completed as quickly as possible.';

const DEFAULT_REQUIREMENTS = [
  // CONFIRMED (7)
  {
    id: 'req-c1',
    status: 'confirmed',
    title: 'Website development',
    category: 'Core Scope',
    sourcePhrase: 'Build a modern website for our fitness studio.',
    explanation: 'Client explicitly requested a new website for their fitness studio.',
    resolutionValue: 'Confirmed in request',
  },
  {
    id: 'req-c2',
    status: 'confirmed',
    title: 'Homepage',
    category: 'Pages',
    sourcePhrase: 'We need a homepage,',
    explanation: 'Homepage is explicitly listed as a required page.',
    resolutionValue: 'Confirmed in request',
  },
  {
    id: 'req-c3',
    status: 'confirmed',
    title: 'Membership plans',
    category: 'Pages',
    sourcePhrase: 'membership plans,',
    explanation: 'A dedicated membership plans section or page is explicitly requested.',
    resolutionValue: 'Confirmed in request',
  },
  {
    id: 'req-c4',
    status: 'confirmed',
    title: 'Trainer profiles',
    category: 'Pages',
    sourcePhrase: 'trainer profiles',
    explanation: 'Trainer profiles page or section is explicitly requested.',
    resolutionValue: 'Confirmed in request',
  },
  {
    id: 'req-c5',
    status: 'confirmed',
    title: 'Contact page',
    category: 'Pages',
    sourcePhrase: 'and a contact page.',
    explanation: 'Contact page is explicitly listed in the required pages.',
    resolutionValue: 'Confirmed in request',
  },
  {
    id: 'req-c6',
    status: 'confirmed',
    title: 'Mobile-friendly requirement',
    category: 'Responsiveness',
    sourcePhrase: 'The website should be mobile-friendly.',
    explanation: 'Responsive mobile support is explicitly stated.',
    resolutionValue: 'Confirmed in request',
  },
  {
    id: 'req-c7',
    status: 'confirmed',
    title: 'Client provides logo',
    category: 'Brand Assets',
    sourcePhrase: 'We will provide the logo,',
    explanation: 'Client confirmed they will supply the studio logo.',
    resolutionValue: 'Confirmed in request',
  },

  // UNCLEAR (3)
  {
    id: 'req-u1',
    status: 'unclear',
    title: '"Modern website"',
    category: 'Design Direction',
    sourcePhrase: 'Build a modern website for our fitness studio.',
    explanation:
      'Visual style, layout references, color palette, and interactive expectations are not defined. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
  {
    id: 'req-u2',
    status: 'unclear',
    title: '"As quickly as possible"',
    category: 'Timeline',
    sourcePhrase: 'We want it completed as quickly as possible.',
    explanation:
      'Urgency is expressed, but no concrete launch date or milestone schedule is specified. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
  {
    id: 'req-u3',
    status: 'unclear',
    title: '"Help with website content"',
    category: 'Content',
    sourcePhrase: 'but we need help with the website content.',
    explanation:
      'Unclear whether the team is responsible for full copywriting, editing client drafts, or sourcing photography. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },

  // MISSING (5)
  {
    id: 'req-m1',
    status: 'missing',
    title: 'Exact deadline',
    category: 'Timeline',
    sourcePhrase: null,
    explanation:
      'No specific target launch date, event tie-in, or milestone schedule has been provided. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
  {
    id: 'req-m2',
    status: 'missing',
    title: 'Budget',
    category: 'Commercials',
    sourcePhrase: null,
    explanation:
      'No project budget range, payment structure, or cost ceiling was mentioned in the request. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
  {
    id: 'req-m3',
    status: 'missing',
    title: 'Hosting responsibility',
    category: 'Infrastructure',
    sourcePhrase: null,
    explanation:
      'The request does not state who will purchase, configure, and maintain domain and web hosting. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
  {
    id: 'req-m4',
    status: 'missing',
    title: 'Number of revisions',
    category: 'Delivery Terms',
    sourcePhrase: null,
    explanation:
      'No limit on design or content revision rounds has been agreed upon. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
  {
    id: 'req-m5',
    status: 'missing',
    title: 'Final approval criteria',
    category: 'Governance',
    sourcePhrase: null,
    explanation:
      'Sign-off stakeholders and acceptance criteria for launch readiness have not been provided. To be confirmed.',
    resolutionValue: 'To be confirmed',
  },
];

const STORAGE_KEYS = {
  REQUEST: 'briefready_request_text',
  ANALYSIS: 'briefready_analysis_data',
  BRIEF_DOC: 'briefready_brief_document',
  DELIVERABLES: 'briefready_deliverables',
  QUESTIONS: 'briefready_client_questions',
};

export const DEFAULT_BRIEF_DOCUMENT = {
  projectOverview:
    'Design and build a mobile-friendly website for a fitness studio, covering core informational and membership pages with a client-provided logo.',
  projectObjectives:
    'Establish an online presence for the fitness studio, present membership plans and trainer profiles clearly, and provide a contact page for prospective members.',
  confirmedDeliverables:
    '• Website development\n• Homepage\n• Membership plans page/section\n• Trainer profiles page/section\n• Contact page\n• Mobile-friendly responsive layout\n• Integration of client-provided studio logo',
  featuresAndRequirements:
    '• Responsive web layout optimized for mobile and desktop viewports\n• Dedicated sections/pages for Homepage, Membership Plans, Trainer Profiles, and Contact',
  contentResponsibilities:
    '• Logo: Client will provide the studio logo.\n• Website copy & imagery: To be confirmed (client requested help with website content; exact copywriting scope not yet defined).',
  technicalConstraints:
    '• Mobile-friendly requirement confirmed.\n• Hosting provider, CMS/tech stack preferences, and third-party integrations: To be confirmed.',
  timeline:
    '• Client requested completion "as quickly as possible".\n• Exact target launch date and milestone schedule: To be confirmed.',
  scopeBoundaries:
    '• Included (Confirmed): Homepage, Membership plans, Trainer profiles, Contact page, mobile-friendly design.\n• Excluded / Unresolved: Budget cap, revision limits, hosting management, and additional integrations (To be confirmed).',
  definitionOfDone:
    '• All confirmed pages implemented and responsive on mobile.\n• Client-provided logo integrated.\n• Final approval criteria and sign-off stakeholders: To be confirmed.',
  unresolvedDecisions:
    '• Visual style for "modern website": To be confirmed\n• Exact launch deadline: To be confirmed\n• Approved project budget: To be confirmed\n• Website content creation responsibility: To be confirmed\n• Hosting responsibility: To be confirmed\n• Number of revisions: To be confirmed\n• Final approval criteria: To be confirmed',
};

export const DEFAULT_DELIVERABLES = [
  { id: 'del-1', label: 'Website development setup & architecture', done: false, unresolved: false },
  { id: 'del-2', label: 'Homepage design & implementation', done: false, unresolved: false },
  { id: 'del-3', label: 'Membership plans page / section', done: false, unresolved: false },
  { id: 'del-4', label: 'Trainer profiles page / section', done: false, unresolved: false },
  { id: 'del-5', label: 'Contact page', done: false, unresolved: false },
  { id: 'del-6', label: 'Mobile-friendly responsive optimization', done: false, unresolved: false },
  { id: 'del-7', label: 'Client-provided logo integration', done: false, unresolved: false },
  { id: 'del-8', label: 'Website content & copywriting — To be confirmed', done: false, unresolved: true },
  { id: 'del-9', label: 'Hosting & domain configuration — To be confirmed', done: false, unresolved: true },
];

export const DEFAULT_QUESTIONS = [
  // HIGH PRIORITY
  {
    id: 'q-h1',
    priority: 'High',
    question: 'What is the expected project completion date?',
    why: 'Prevents unrealistic scheduling and allows accurate sprint planning around a concrete launch milestone.',
    relatedRequirement: 'Missing: Exact deadline / Unclear: "As quickly as possible"',
    resolved: false,
  },
  {
    id: 'q-h2',
    priority: 'High',
    question: 'What is the approved project budget?',
    why: 'Determines appropriate design complexity, tooling, and level of content support without commercial surprises.',
    relatedRequirement: 'Missing: Budget',
    resolved: false,
  },
  {
    id: 'q-h3',
    priority: 'High',
    question: 'Who will provide the website content?',
    why: 'Clarifies whether the delivery team is writing copy from scratch or editing drafts supplied by the studio.',
    relatedRequirement: 'Unclear: "Help with website content"',
    resolved: false,
  },
  // MEDIUM PRIORITY
  {
    id: 'q-m1',
    priority: 'Medium',
    question: 'Which hosting provider should be used?',
    why: 'Establishes account ownership, deployment workflow, SSL setup, and ongoing maintenance responsibility.',
    relatedRequirement: 'Missing: Hosting responsibility',
    resolved: false,
  },
  {
    id: 'q-m2',
    priority: 'Medium',
    question: 'How many revision rounds are expected?',
    why: 'Protects project timeline and budget by setting clear boundaries on design and copy iteration cycles.',
    relatedRequirement: 'Missing: Number of revisions',
    resolved: false,
  },
  {
    id: 'q-m3',
    priority: 'Medium',
    question: 'Who will approve the final website?',
    why: 'Identifies the final decision-maker and avoids late-stage feedback delays before launch.',
    relatedRequirement: 'Missing: Final approval criteria',
    resolved: false,
  },
  // LOW PRIORITY
  {
    id: 'q-l1',
    priority: 'Low',
    question: 'Are there preferred design references?',
    why: 'Aligns on what "modern website" means visually before wireframing or UI design begins.',
    relatedRequirement: 'Unclear: "Modern website"',
    resolved: false,
  },
  {
    id: 'q-l2',
    priority: 'Low',
    question: 'Are there additional integrations planned?',
    why: 'Surfaces hidden technical scope such as class booking, payment gateways, or CRM forms early.',
    relatedRequirement: 'Scope Boundaries / Technical Constraints (To be confirmed)',
    resolved: false,
  },
];

const BriefContext = createContext(null);

function buildAnalysisFromText(text) {
  const normalized = text.trim();
  const isFitnessSample =
    normalized.toLowerCase().includes('fitness studio') &&
    normalized.toLowerCase().includes('membership plans');

  if (isFitnessSample) {
    return {
      status: 'Completed',
      analyzedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      originalRequest: normalized,
      requirements: DEFAULT_REQUIREMENTS,
    };
  }

  // For custom pasted requests, only quote phrases actually present in the input text
  // and keep unresolved items explicitly marked as Missing / "To be confirmed".
  const sentences = normalized
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter(Boolean);

  const extracted = [];

  if (sentences.length > 0) {
    extracted.push({
      id: `req-custom-c1-${Date.now()}`,
      status: 'confirmed',
      title: 'Primary project objective',
      category: 'Core Scope',
      sourcePhrase: sentences[0],
      explanation: 'Extracted directly from the opening statement of the client request.',
      resolutionValue: 'Confirmed in request',
    });
  }

  if (sentences.length > 1) {
    extracted.push({
      id: `req-custom-u1-${Date.now()}`,
      status: 'unclear',
      title: 'Scope & quality expectations require clarification',
      category: 'Clarification',
      sourcePhrase: sentences[1],
      explanation:
        'Additional details are needed to define exact deliverables and acceptance scope. To be confirmed.',
      resolutionValue: 'To be confirmed',
    });
  }

  // Always include standard Missing governance/commercial checks unless explicitly detailed
  const missingDefaults = DEFAULT_REQUIREMENTS.filter((r) => r.status === 'missing').map(
    (item, idx) => ({
      ...item,
      id: `req-custom-m${idx}-${Date.now()}`,
    })
  );

  return {
    status: 'Completed',
    analyzedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    originalRequest: normalized,
    requirements: [...extracted, ...missingDefaults],
  };
}

export function BriefProvider({ children }) {
  const [requestText, setRequestText] = useState(() => {
    try {
      return localStorage.getItem(STORAGE_KEYS.REQUEST) ?? FITNESS_SAMPLE_REQUEST;
    } catch {
      return FITNESS_SAMPLE_REQUEST;
    }
  });

  const [analysis, setAnalysis] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEYS.ANALYSIS);
      if (saved) return JSON.parse(saved);
    } catch {
      // ignore storage errors
    }
    return {
      status: 'Completed',
      analyzedAt: 'Ready',
      originalRequest: FITNESS_SAMPLE_REQUEST,
      requirements: DEFAULT_REQUIREMENTS,
    };
  });

  const [briefDoc, setBriefDoc] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEYS.BRIEF_DOC);
      if (saved) return JSON.parse(saved);
    } catch {
      // ignore storage errors
    }
    return DEFAULT_BRIEF_DOCUMENT;
  });

  const [deliverables, setDeliverables] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEYS.DELIVERABLES);
      if (saved) return JSON.parse(saved);
    } catch {
      // ignore storage errors
    }
    return DEFAULT_DELIVERABLES;
  });

  const [questions, setQuestions] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEYS.QUESTIONS);
      if (saved) return JSON.parse(saved);
    } catch {
      // ignore storage errors
    }
    return DEFAULT_QUESTIONS;
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.REQUEST, requestText);
    } catch {
      // ignore storage errors
    }
  }, [requestText]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.ANALYSIS, JSON.stringify(analysis));
    } catch {
      // ignore storage errors
    }
  }, [analysis]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.BRIEF_DOC, JSON.stringify(briefDoc));
    } catch {
      // ignore storage errors
    }
  }, [briefDoc]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.DELIVERABLES, JSON.stringify(deliverables));
    } catch {
      // ignore storage errors
    }
  }, [deliverables]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.QUESTIONS, JSON.stringify(questions));
    } catch {
      // ignore storage errors
    }
  }, [questions]);

  const runAnalysis = (textToAnalyze) => {
    const next = buildAnalysisFromText(textToAnalyze);
    setRequestText(textToAnalyze);
    setAnalysis(next);
    return next;
  };

  const updateRequirement = (id, updates) => {
    setAnalysis((prev) => ({
      ...prev,
      requirements: prev.requirements.map((req) =>
        req.id === id ? { ...req, ...updates } : req
      ),
    }));
  };

  return (
    <BriefContext.Provider
      value={{
        requestText,
        setRequestText,
        analysis,
        runAnalysis,
        updateRequirement,
        briefDoc,
        setBriefDoc,
        deliverables,
        setDeliverables,
        questions,
        setQuestions,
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
