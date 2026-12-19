# HTTP API

Start the API and open /docs for the generated schema or /openapi.json for clients. Routes below are relative to /api/v1. Use Authorization with a Bearer access token. Health is available at /health. Public config returns the sign-in mode and, when GitHub login is enabled, the project URL and publishable key. Local login takes a password. Hosted mode validates Supabase Auth sessions remotely.

| Resource | Routes |
| --- | --- |
| Access | GET /config, POST /login, POST /logout, GET /me, GET or POST /workspace |
| Clients | GET or POST /clients, GET /clients/{id}, GET /clients/{id}/history, POST /clients/{id}/contacts |
| Projects and developers | GET or POST /projects, GET or POST /developers, GET or PATCH /developers/{id} |
| Feedback | GET or POST /feedback, GET /feedback/{id}, POST /feedback/{id}/process |
| Execution | GET /agent-runs, GET /agent-runs/{id}, GET /agent-runs/{id}/events |
| Memory | GET /clients/{id}/memory, PATCH /clients/{id}/memory/settings, POST /clients/{id}/memory/notes, POST /clients/{id}/memory/recall, POST /clients/{id}/memory/sync, DELETE /clients/{id}/memory/{document} |
| Review | GET /tickets, GET or PATCH /tickets/{id}, POST /tickets/{id}/approve, /reject, /sync or /recover |
| Learning | POST /tickets/{id}/resolve, POST /resolutions/{id}/verify, POST /resolutions/{id}/confirm |
| Commitments | GET or POST /promises, PATCH /promises/{id} |
| GitHub | POST /integrations/github/connect, GET /integrations/github/status, DELETE /integrations/github |
| Workspace | GET or PATCH /settings, GET /audit-logs |

GET /workspace returns the signed-in member, workspace settings, clients, projects, developers, feedback, ticket summaries, promises and recent agent-runs. The dashboard uses one request and a single scoped connection. Open /tickets/{id} for the full issue, preview and model output. The individual endpoints remain available.

When GET /config returns `github_signup: true`, GitHub sign-in sends an authenticated POST /workspace with `{}`. It returns the same dashboard data, creating a personal workspace only when membership is missing. The server derives the account and role. Subsequent list refreshes use GET. The password demo and invitation-only servers use GET directly. GET never creates membership.

For an unconfirmed publication, use Sync first. Only an admin who has checked GitHub may call POST /tickets/{id}/recover with the current publication_id and checked_repository set to true. It can return the ticket to review after five minutes and a new search. It never publishes. See [publication recovery](github-integration.md).

## Example intake and polling

Supply real workspace IDs from GET /clients and GET /projects. Explicit confirmation is required when there is no verified contact.

~~~json
{
  "client_id": "<client UUID>",
  "project_id": "<project UUID>",
  "source": "manual",
  "confirmed": true,
  "original_content": "The dashboard takes twelve seconds to load again."
}
~~~

POST to /feedback. Use the returned id in /feedback/{id}/process and send one of the bodies below.

| Body | Behavior |
| --- | --- |
| {"memory":true} | Analyze and draft. A disabled client policy forces memory off. |
| {"memory":false} | Analyze current input only. Never retain. |
| {"memory":true,"compare":true} | Pair decisions using one extraction. Only the on branch may retain. No publication or drafts. |

A 202 response contains the run id. Poll /agent-runs/{id} about once per second until complete, failed or retention_pending. Retry retention via memory/sync without republishing. The run contains stage durations, issue data, evidence, ticket IDs and both decisions when comparing.

The API returns 401 for absent or expired credentials, 403 for a missing role, 404 for unavailable records, 409 for incompatible workflow state or duplicate references, 422 for validation errors, 429 for request limits and 502/503 for some provider failures. A failed asynchronous provider call is reported in the run. Never infer ticket creation from HTTP 202.

Approval requires the preview returned by GET /tickets/{id}. Example body for an unassigned ticket:

~~~json
{"approved":true,"reviewed":true,"preview":"<value from the displayed draft>"}
~~~

An interrupted job is marked failed on the next workspace run list, status check or retry after a single-process API restart. A fresh run reuses existing drafts by source. Publication always requires an independent action.

Admin notes require feedback_id, category, content and reviewed=true. Use a verbatim preference, requirement or decision from that feedback. For category shared, supply a verified resolution_id for the same message and a generalized technical lesson. Call memory/sync to deliver staged documents. The recall body accepts project_id, query and optional reflect or shared. Shared lessons use a separate bank and cannot be reflected.
