# Access and data handling

The public `/demo` route renders a fixed, read-only example inside the web app. It does not load a session, create a user or access any workspace API. Everything in that example is public. The password-protected local demo database is separate and can change independently.

Supabase sign-in is checked through the project's Auth user endpoint. Client-provided organization IDs, roles and profile metadata cannot grant membership. The service resolves auth_user_id under a self-read policy, then applies the resulting scope with transaction-local database settings. Local mode uses a generated password, expiring server sessions and a single seeded workspace. Do not deploy local mode publicly.

Admin operations include changing integration destinations, managing developer availability, verifying fixes, recording customer confirmation, setting memory policy, deleting memory and approving publication. The backend binds the GitHub destination to one workspace. Agents cannot approve a draft, change policy or execute tools. The first version limits sign-in and API traffic in process. Hosted deployments need platform request limits and appropriate operational monitoring.

Feedback is untrusted. The original stays in the database. Provider prompts remove common emails, phone numbers and credential patterns. This filter is incomplete. Use synthetic data for the hackathon. Do not paste confidential messages. Generated drafts may contain client details and Markdown. Review every line before publication. Secrets belong in server environment variables. No management key is required in the browser.

Deleting a memory removes its provider document and provenance row. It does not erase original feedback, old run snapshots, records already posted on GitHub or backups. Expired items are excluded from new decisions. Pending delivery and manual deletions should be reviewed by an operator. Hindsight, Groq, Supabase and GitHub have independent data policies.

## Limits before real customer use

Use separate production credentials, replace any key previously shared in a screenshot, restrict origins, validate OAuth redirects and test data handling and backup recovery. A single API instance is suitable for the demo. Background tasks and local sessions are process-bound. Terminal audit rows are protected from edits by the application role. Hosting, backups and account recovery require separate operational review.

The API bounds request data before parsing, including streaming bodies. The local server uses the socket address. Configure TRUSTED_PROXY_HOPS only behind a trusted ingress that appends a verified client address, counting from the right. The Render example assumes one such hop and disables Uvicorn header rewriting. Verify with two clients before hosting and adjust the hop count to the actual proxy chain. Use one API process per database for interrupted-run recovery.

## GitHub workspaces

Configure the GitHub provider as in [deployment](deployment.md). Use the Supabase callback and exactly `http://127.0.0.1:5173/` for the local return address. Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY in the ignored .env. Restart the API. Complete [PKCE sign-in](https://supabase.com/docs/guides/auth/sessions/pkce-flow) in the same tab. Only the requested path is restored, without query or fragment.

| Access | Behavior |
| --- | --- |
| Local password | Opens the seeded demo. The reserved demo subject is rejected on the OAuth path. |
| Local with signup off | A numeric LOCAL_GITHUB_ID enables one GitHub account with its own workspace. Leave blank to disable OAuth locally. |
| Hosted with signup off | Existing memberships only. Local passwords are disabled. |
| GITHUB_WORKSPACE_SIGNUP=true | Accept any verified GitHub account, overriding the local ID restriction. Existing users retain their workspace and role. First-time users become admins of a new empty organization. |

The API validates sessions with Supabase Auth and checks the server-returned [GitHub identity](https://supabase.com/docs/guides/auth/identities). The Supabase user UUID determines membership. A display name or email cannot select an organization or grant a role. The local database and a hosted database have independent memberships. Each database allows one workspace per subject. Provision teammates before they use self-service.

Keep the OAuth client secret in Supabase. Sign-in never connects a repository. Each workspace has separate records and memory banks. The API's Hindsight and Groq accounts are shared, and regular workspaces have no individual spending limit. Review provider quotas before opening signup publicly.
