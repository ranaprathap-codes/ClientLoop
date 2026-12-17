# Hosted deployment

## Supabase

1. For an upgrade, stop old API workers and run the [legacy publication check](github-integration.md#upgrading-early-development-builds) before changing the schema. Apply outstanding files in database/migrations once in order, through 20261217123500_legacy_memory_deletion.sql, before starting the API. Check access to the original Hindsight project before deleting any [pre-upgrade memory](memory-architecture.md#sync-and-deletion). Keep clientloop private and check row policies. Never use the migration role to run the API.
2. Provision a random password for clientloop_app through a trusted administrator connection. In Connect choose the session pooler for IPv4. Replace the default postgres username prefix with clientloop_app, retain the project suffix, URL-encode the password and use TLS. See [Supabase connections](https://supabase.com/docs/guides/database/connecting-to-postgres).
3. Register a GitHub OAuth app using the callback shown under Supabase Authentication → Sign In / Providers → GitHub. Save the client ID and secret in Supabase only. Enable the provider. Set Site URL and the exact frontend redirect. See [GitHub authentication](https://supabase.com/docs/guides/auth/social-sign-in/auth-github).
4. After the first sign-in an administrator provisions membership for the verified Auth user UUID. Use an existing organization when joining a team. For a new workspace the following template requires operator-supplied values.

~~~sql
with org as (
  insert into clientloop.organizations (name) values ('Your team') returning id
)
insert into clientloop.users (organization_id,auth_user_id,name,email,role)
select org.id, '<verified auth user UUID>'::uuid, '<name>', '<email>', 'admin' from org;
~~~

A session without membership receives 403. Never trust profile metadata for access. Keep synthetic seeds local.

For a local OAuth rehearsal use [the optional local setup](security.md) with the loopback URL. Before launch, replace that Site URL with the team's HTTPS origin, review allowed redirects and remove local redirects from production. Do not set LOCAL_GITHUB_ID or LOCAL_PASSWORD on hosted services. The GitHub provider credential and issue-writing credential serve separate purposes.

## Render API

Use the repository's render.yaml blueprint or configure the service manually. Confirm the free plan and desired commit before deploying.

* Use Python 3.12 and install backend/requirements.txt with pip. Launch uvicorn as in the blueprint with Render's PORT variable. Use /health and a single process.
* Set APP_MODE=supabase, MEMORY_PROVIDER=hindsight and ALLOWED_ORIGIN to the exact Vercel origin without a trailing slash.
* Set DATABASE_URL for the restricted role, SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, GROQ_API_KEY, HINDSIGHT_URL and HINDSIGHT_API_KEY on the service. For GitHub add GITHUB_TOKEN, GITHUB_REPOSITORY and GITHUB_ORGANIZATION_ID. Never send the migration password or the local CLI adapter to Render.
* Free instances may sleep. On a single-instance restart, the first workspace run lookup marks interrupted jobs failed so the operator can retry. Confirm the proxy hop count described in [access and data handling](security.md). See [Render FastAPI](https://render.com/docs/deploy-fastapi) and [free service limits](https://render.com/docs/free).

## Vercel frontend

Use apps/web as root, Vite, npm ci, npm run build and dist. Set VITE_API_URL to the Render HTTPS origin without a trailing slash. The checked-in rewrite supports deep links. See [Vercel Vite guidance](https://vercel.com/docs/frameworks/frontend/vite). Update Supabase redirects and backend CORS.

## Release handoff

- Build the tested commit from the team's chosen branch. Confirm both workflows, the Docker Compose smoke check and the release diff.
- Rotate demo provider keys before release. Use a separate private workspace and an issue credential restricted to the approved repository. Verify the organization mapping.
- Confirm the frontend knows only VITE_API_URL. Check the exact allowed origin, OAuth callback, frontend return URL, membership UUID and database role against the destination environment.
- Keep one API process. Confirm the trusted proxy hop configuration and which address is rate limited using two independent clients. Check backup and restore procedures with the database operator.
- Rehearse a synthetic report, memory off and on, a reviewed draft and sign-out. Publish only in an authorized sandbox. Validate that another signed-in user without membership sees no workspace records.

## Verification and rollback

Check /health and /api/v1/config, sign in, verify membership, navigate to a nested route, test memory, then sign out. Do not expose local mode publicly.

For a frontend rollback, keep the current API if compatible. For an API rollback, stop traffic and workers first. Preserve the upgraded ledger, migration history and audit records. An earlier API can send staged notes during analysis, comparison or verification without an admin choosing **Sync pending**. The deletion flag cannot prevent that transfer.

Only start a replacement API that enforces the [delivery rules](memory-architecture.md#sync-and-deletion) and passes the [rollback checks](testing.md#api-rollback-checks). If no compatible build is available, keep the API offline until the fix is backported or a corrected build is ready. Never run old and new workers together.
