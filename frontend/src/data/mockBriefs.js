export const SAMPLE_REQUEST_TEXT = `Hey team! We need to revamp our B2B client onboarding portal before Q3. Definitely need SSO login (Google + Okta) and a dashboard where clients can upload compliance PDFs and track approval status. Also want some kind of automated notifications when docs expire, maybe Slack or email? Budget is flexible around $25k-$35k depending on whether we include the mobile app view or just responsive web. Let's aim to launch in 8 weeks—oh, and our legal team still needs to confirm data retention rules.`;

export const SAMPLE_ANALYSIS = {
  id: 'brief-101',
  title: 'B2B Client Onboarding Portal Revamp',
  client: 'Northstar Logistics',
  channel: 'Email Thread • 4 messages',
  clarityScore: 68,
  requirements: [
    {
      id: 'req-1',
      status: 'confirmed',
      title: 'SSO Authentication (Google & Okta)',
      evidence: '“Definitely need SSO login (Google + Okta)”',
      category: 'Security & Auth',
    },
    {
      id: 'req-2',
      status: 'confirmed',
      title: 'Compliance PDF Upload & Approval Tracker',
      evidence: '“a dashboard where clients can upload compliance PDFs and track approval status”',
      category: 'Core Portal',
    },
    {
      id: 'req-3',
      status: 'unclear',
      title: 'Expiration Notification Channels',
      evidence: '“automated notifications when docs expire, maybe Slack or email?”',
      category: 'Notifications',
    },
    {
      id: 'req-4',
      status: 'unclear',
      title: 'Mobile Scope (Native vs Responsive Web)',
      evidence: '“depending on whether we include the mobile app view or just responsive web”',
      category: 'Platform Scope',
    },
    {
      id: 'req-5',
      status: 'missing',
      title: 'Data Retention & Compliance Policy',
      evidence: '“our legal team still needs to confirm data retention rules”',
      category: 'Legal & Governance',
    },
    {
      id: 'req-6',
      status: 'missing',
      title: 'Exact Q3 Launch Cutoff & Milestone Sign-offs',
      evidence: 'No hard calendar date or stakeholder sign-off cadence specified.',
      category: 'Timeline',
    },
  ],
  deliverables: [
    { id: 'del-1', label: 'SSO Integration (Google Workspace + Okta SAML)', done: true },
    { id: 'del-2', label: 'Client Compliance Document Upload & Status Pipeline', done: true },
    { id: 'del-3', label: 'Automated Expiration Alert Engine (Channel TBD)', done: false },
    { id: 'del-4', label: 'Responsive Web Portal UI (Mobile App Deferred)', done: false },
  ],
  questions: [
    {
      id: 'q-1',
      priority: 'High',
      question: 'Should expiration alerts launch with email only, or is Slack webhook integration required for v1?',
    },
    {
      id: 'q-2',
      priority: 'High',
      question: 'What are the legal data retention and audit-log requirements for uploaded compliance PDFs?',
    },
    {
      id: 'q-3',
      priority: 'Medium',
      question: 'Can we lock scope to responsive web for the 8-week timeline and treat native mobile as Phase 2?',
    },
  ],
};

export const MOCK_SAVED_BRIEFS = [
  SAMPLE_ANALYSIS,
  {
    id: 'brief-102',
    title: 'FinTech Analytics & Billing Dashboard',
    client: 'VeloPay Inc.',
    channel: 'Slack #product-scope',
    clarityScore: 84,
    requirements: [
      {
        id: 'r-201',
        status: 'confirmed',
        title: 'Multi-tenant Role-Based Access Control',
        evidence: '“Admins, Finance, and Read-Only auditors must have separate permissions.”',
        category: 'Access Control',
      },
      {
        id: 'r-202',
        status: 'confirmed',
        title: 'CSV & PDF Monthly Invoice Exports',
        evidence: '“Customers need one-click CSV and branded PDF exports.”',
        category: 'Reporting',
      },
      {
        id: 'r-203',
        status: 'unclear',
        title: 'Real-time vs Hourly Metric Refresh',
        evidence: '“Charts should feel live, though 15-min caching might be okay.”',
        category: 'Performance',
      },
    ],
    deliverables: [
      { id: 'd-201', label: 'RBAC Policy Matrix & Role Switcher', done: true },
      { id: 'd-202', label: 'Branded PDF & CSV Export Service', done: true },
      { id: 'd-203', label: 'Usage Telemetry Aggregation Pipeline', done: false },
    ],
    questions: [
      {
        id: 'q-201',
        priority: 'Medium',
        question: 'Is a 15-minute data refresh SLA acceptable for the executive revenue chart?',
      },
    ],
  },
  {
    id: 'brief-103',
    title: 'Healthcare Patient Intake Redesign',
    client: 'CareBridge Clinic',
    channel: 'Discovery Call Transcript',
    clarityScore: 52,
    requirements: [
      {
        id: 'r-301',
        status: 'confirmed',
        title: 'Digital Consent Form Signing',
        evidence: '“Patients must sign intake forms on tablet or phone before arrival.”',
        category: 'Intake',
      },
      {
        id: 'r-302',
        status: 'missing',
        title: 'EHR Integration API Specification',
        evidence: 'No EHR vendor or FHIR endpoint documentation provided yet.',
        category: 'Integrations',
      },
      {
        id: 'r-303',
        status: 'missing',
        title: 'HIPAA BAA & Hosting Region Requirements',
        evidence: 'Compliance hosting constraints not yet confirmed.',
        category: 'Compliance',
      },
    ],
    deliverables: [
      { id: 'd-301', label: 'Mobile-first Patient Intake & Signature Flow', done: false },
      { id: 'd-302', label: 'EHR Webhook Adapter (Pending Spec)', done: false },
    ],
    questions: [
      {
        id: 'q-301',
        priority: 'High',
        question: 'Which EHR system are we integrating with, and do you have sandbox API credentials?',
      },
      {
        id: 'q-302',
        priority: 'High',
        question: 'Do we need a signed HIPAA BAA prior to staging environment deployment?',
      },
    ],
  },
];

export const ANALYTICS_TREND_DATA = [
  { month: 'Jan', confirmed: 54, unclear: 28, missing: 18 },
  { month: 'Feb', confirmed: 61, unclear: 24, missing: 15 },
  { month: 'Mar', confirmed: 68, unclear: 20, missing: 12 },
  { month: 'Apr', confirmed: 74, unclear: 17, missing: 9 },
  { month: 'May', confirmed: 81, unclear: 13, missing: 6 },
  { month: 'Jun', confirmed: 86, unclear: 10, missing: 4 },
];
