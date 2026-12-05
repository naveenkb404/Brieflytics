# BriefReady Frontend ↔ Backend Integration Contract

This guide documents how the existing React + Vite frontend (`src/`) connects to the FastAPI backend (`backend/app/`) without altering the established UI design.

## 1. Base URL, CORS & Headers

- **Development Base URL**: `http://localhost:8000` (API prefix: `/api/v1`)
- **CORS Allowed Origins**: `FRONTEND_URL` (`http://localhost:5173`), `http://127.0.0.1:5173`, `http://localhost:4173`, plus comma-separated `CORS_ORIGINS` in production.
- **Required Headers**:
  ```http
  Content-Type: application/json
  Authorization: Bearer <access_token>
  ```
- **Token Refresh**: When an API call returns `401 Unauthorized`, call `POST /api/v1/auth/refresh` with `{ "refresh_token": "<token>" }`.

## 2. Standard Error Response Structure

All `4xx` / `5xx` errors return a consistent JSON envelope:

```json
{
  "error": {
    "type": "http_error | validation_error | payload_too_large | internal_server_error",
    "status_code": 400,
    "detail": "Human-readable message or validation error list"
  }
}
```

## 3. Field Name Reconciliation (Frontend ↔ Backend)

The React demo state (`src/context/BriefContext.jsx`) uses camelCase UI keys while the PostgreSQL/Pydantic API uses snake_case. Map them at the API client adapter layer:

| Domain | Frontend Field (`BriefContext.jsx`) | Backend Schema Field | Notes |
| --- | --- | --- | --- |
| **Submission** | `requestText` | `original_request` | Min 20 chars, max 25,000 chars |
| **Requirement** | `status` (`confirmed` \| `unclear` \| `missing`) | `classification` (`CONFIRMED` \| `UNCLEAR` \| `MISSING`) | Case-normalize on adapter |
| **Requirement** | `sourcePhrase` | `source_excerpt` | Always `null` when `MISSING` |
| **Brief** | `projectOverview` | `project_overview` | Editable string |
| **Brief** | `projectObjectives` | `objectives` | Editable string |
| **Brief** | `confirmedDeliverables` | `deliverables` | Editable string |
| **Brief** | `contentResponsibilities` | `responsibilities` | Editable string |
| **Brief** | `technicalConstraints` | `technical_constraints` | Editable string |
| **Brief** | `scopeBoundaries` | `scope_boundaries` | Editable string |
| **Brief** | `definitionOfDone` | `definition_of_done` | Editable string |
| **Brief** | `unresolvedDecisions` | `unresolved_decisions` | Editable string |
| **Checklist** | `label` | `title` | Editable string |
| **Checklist** | `done` | `is_completed` | Boolean |
| **Checklist** | `!unresolved` | `is_confirmed` | Boolean |
| **Question** | `why` | `reason` | String |
| **Question** | `priority` (`High` \| `Medium` \| `Low`) | `priority` (`HIGH` \| `MEDIUM` \| `LOW`) | Case-normalize |
| **Question** | `resolved` | `is_resolved` | Boolean |

## 4. Endpoint Contract (12 Core & Advanced Areas)

1. **Authentication**: `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `POST /api/v1/auth/refresh`
2. **Projects**: `POST /api/v1/projects/`, `GET /api/v1/projects/?skip=0&limit=20`, `GET/PATCH/DELETE /api/v1/projects/{project_id}`
3. **Submissions**: `POST /api/v1/submissions/` (`409` on duplicate identical request), `GET /api/v1/submissions/`, `GET/DELETE /api/v1/submissions/{submission_id}`
4. **AI Analysis**: `POST /api/v1/submissions/{submission_id}/analyze` (rate-limited; `429` if exceeded; sets `PROCESSING` → `COMPLETED` or `FAILED`), `GET /api/v1/analysis/{analysis_id}`, `GET /api/v1/submissions/{submission_id}/analysis`
5. **Requirements**: `GET /api/v1/analysis/{analysis_id}/requirements`, `PATCH /api/v1/requirements/{requirement_id}`
6. **Project Briefs**: `POST /api/v1/analysis/{analysis_id}/generate-brief`, `GET/PATCH /api/v1/briefs/{brief_id}`, `GET /api/v1/projects/{project_id}/brief`
7. **Checklists**: `GET/POST /api/v1/briefs/{brief_id}/checklist`, `PATCH/DELETE /api/v1/checklist/{item_id}`
8. **Client Questions**: `GET /api/v1/analysis/{analysis_id}/questions`, `PATCH /api/v1/questions/{question_id}`, `POST /api/v1/questions/{question_id}/resolve`
9. **Client Alignment Portal**: `POST/GET /api/v1/projects/{project_id}/alignment`, `GET /api/v1/alignment/{token}`, `POST /api/v1/alignment/{token}/responses`, `POST /api/v1/alignment/{token}/submit`
10. **Scope Intelligence**: `GET /api/v1/projects/{project_id}/scope-intelligence`
11. **Scope Changes**: `POST /api/v1/projects/{project_id}/scope-changes/analyze` (rate-limited)
12. **SoW Generator**: `POST /api/v1/projects/{project_id}/sow/generate` (rate-limited)
