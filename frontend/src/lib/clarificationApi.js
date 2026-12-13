import { apiFetch } from './api';

export function createClarificationForm(projectId, payload) {
  return apiFetch(`/api/v1/projects/${projectId}/clarification-forms`, {
    method: 'POST',
    body: payload,
  });
}

export function listClarificationForms(projectId) {
  return apiFetch(`/api/v1/projects/${projectId}/clarification-forms`);
}

export function publishClarificationForm(formId) {
  return apiFetch(`/api/v1/clarification-forms/${formId}/publish`, {
    method: 'POST',
  });
}

export function listClarificationResponses(projectId) {
  return apiFetch(`/api/v1/projects/${projectId}/clarification-responses`);
}

export function reviewClarificationResponse(responseId, payload) {
  return apiFetch(`/api/v1/clarification-responses/${responseId}/review`, {
    method: 'POST',
    body: payload,
  });
}

export function listClarificationAudit(projectId) {
  return apiFetch(`/api/v1/projects/${project_id_safe(projectId)}/clarification-audit`);
}

export function listApprovedClarifications(projectId, applicationStatus = null) {
  const query = applicationStatus
    ? `?application_status=${encodeURIComponent(applicationStatus)}`
    : '';
  return apiFetch(
    `/api/v1/projects/${project_id_safe(projectId)}/approved-clarifications${query}`
  );
}

export function applyClarificationToScope(responseId, payload = {}) {
  return apiFetch(
    `/api/v1/clarification-responses/${encodeURIComponent(responseId)}/apply`,
    {
      method: 'POST',
      body: payload,
    }
  );
}

export function listProjectScopeVersions(projectId) {
  return apiFetch(
    `/api/v1/projects/${project_id_safe(projectId)}/scope-versions`
  );
}

export function getClarificationTraceability(projectId) {
  return apiFetch(
    `/api/v1/projects/${project_id_safe(projectId)}/clarification-traceability`
  );
}

function project_id_safe(projectId) {
  return encodeURIComponent(projectId);
}

export function getPublicClarificationForm(token) {
  return apiFetch(`/api/v1/clarify/${encodeURIComponent(token)}`, {
    credentials: 'omit',
  });
}

export function submitPublicClarificationForm(token, payload) {
  return apiFetch(`/api/v1/clarify/${encodeURIComponent(token)}/submit`, {
    method: 'POST',
    credentials: 'omit',
    body: payload,
  });
}
