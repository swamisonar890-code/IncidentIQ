# API guide

Interactive OpenAPI docs: `/docs`; machine-readable contract: `/openapi.json`. All `/api` endpoints except registration and login require `Authorization: Bearer <access_token>`. A user cannot access another user's incidents, actions or private documents.

| Method | Route | Description |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | email + password; token |
| GET | /api/me | Current identity and role |
| GET | /api/dashboard, /api/scenarios | Overview and scenario catalog |
| POST/GET | /api/incidents | Create with scenario + seed; list |
| GET | /api/incidents/{id} | Incident telemetry and investigation |
| GET/POST | /api/incidents/{id}/logs | Filter or multipart upload |
| POST | /api/incidents/{id}/investigate | Run bounded investigation |
| POST | /api/incidents/{id}/assistant | question; extractive evidence |
| POST | /api/incidents/{id}/actions | Propose safe action |
| GET | /api/actions | Approval queue |
| POST | /api/actions/{id}/decision | approve boolean |
| POST | /api/incidents/{id}/resolve | Human manual resolution |
| GET | /api/incidents/{id}/report?format=pdf | Also md/json |
| GET/POST | /api/documents | List or multipart upload, service/visibility |
| GET | /api/documents/{id}, /api/search?q=... | Chunks or ranked evidence |
| GET/POST | /api/evaluation | Latest result or run benchmark |
| GET | /api/audit | Own audit events |
| GET/PUT | /api/users, /api/users/{id} | Admin list / role change |

Responses use standard HTTP status codes: 401 unauthenticated, 403 insufficient role, 404 absent or inaccessible resource, 409 conflicting state, 413 oversized upload, 422 invalid input, 429 rate limit. Consult generated OpenAPI for parameter details.
