# ClientLoop

ClientLoop turns a client report into a reviewable engineering ticket. It recalls relevant complaints and technically verified resolutions from Hindsight, checks those sources in PostgreSQL and explains its priority and developer recommendations. An administrator decides whether to publish to GitHub.

[Local setup](#set-up-a-fresh-local-workspace) · [Keys](#which-keys-do-i-need) · [Shared Supabase workspace](#join-the-shared-supabase-workspace) · [Tests](#run-the-tests)

## Set up a fresh local workspace

**No API keys are needed to explore the dashboard, save feedback or run the default tests.** Each developer generates their own local login and database passwords.

### 1. Install and initialize once

Install Git, Python 3.12, Node.js 22.12+ and Docker with Compose. Start Docker, then run these commands in PowerShell. If you already cloned the repo, start in its root and skip the first two lines.

On Windows, choose a folder that restricts access to your account. The generated `.env` inherits the folder's permissions.

~~~powershell
git clone https://github.com/ranaprathap-codes/ClientLoop.git
Set-Location ClientLoop
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm.cmd --prefix apps/web ci
python scripts/init_local.py
~~~

Skip `init_local.py` if the root `.env` already exists. Never share or commit it.

On macOS or Linux, use `cd`, `python3.12 -m venv .venv`, `source .venv/bin/activate` and `npm`. The script creates new `.env` files with owner-only permissions (`0600`). For an existing file, run `chmod 600 .env` before adding keys.

### 2. Start the database and API

In the same terminal, start PostgreSQL on port 55437, apply the schema and load synthetic data. If you already run PostgreSQL 17+, see the alternatives below first.

~~~powershell
docker compose up -d --wait db
python scripts/migrate.py
python scripts/seed.py
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
~~~

<details>
<summary>Other setups for step 2</summary>

**Existing PostgreSQL 17+** — Point `MIGRATION_DATABASE_URL` and `DATABASE_URL` in `.env` at a dedicated empty local database. The migration user needs permission to create a role. Use `clientloop_app` with a separate password for the application. Run the three Python commands above.

**API and database in Docker** — Replace step 2 with these commands. Compose runs the migrations on startup. Use the Python setup above if you need local GitHub sign-in or the GitHub CLI.

~~~powershell
docker compose up --build -d api
docker compose run --rm --no-deps migrate python scripts/seed.py
~~~

</details>

### 3. Start the web app and check it works

Keep the API running. In a second terminal at the repo root, run `npm.cmd --prefix apps/web run dev`.

1. Open [ClientLoop](http://127.0.0.1:5173) and enter the value of `LOCAL_PASSWORD` from your own `.env` under **Local demo password**. GitHub sign-in is optional.
2. Open **Memory explorer**, select **Cedar & Co** and click **Sync pending**. With the defaults, expect **Local lexical memory** and **0 failed**. You can also inspect the [API docs](http://127.0.0.1:8000/docs).

## Which keys do I need?

Add only the settings you need to the root `.env`. See [`.env.example`](.env.example) for defaults.

- **Python API** — Stop Uvicorn and rerun the command from step 2.
- **Docker API** — Run `docker compose up -d api` to recreate the container with the changed settings. A restart alone keeps the old environment.

Sign back in and check **Integrations** for the expected services and GitHub repository before analyzing feedback, syncing memory or publishing issues.

| To try | Settings |
| --- | --- |
| Dashboard, local search and automated tests | No external keys. Keep `APP_MODE=local` and `MEMORY_PROVIDER=local`. |
| Analyze feedback or run a comparison | Set `GROQ_API_KEY` for issue extraction. The default model is `openai/gpt-oss-120b`. |
| Use real Hindsight memory and reflection | Set `MEMORY_PROVIDER=hindsight`, `HINDSIGHT_URL=https://api.hindsight.ai` and `HINDSIGHT_API_KEY`. |
| Sign in to the local demo with GitHub | Configure [local OAuth](docs/security.md#optional-github-access-to-the-local-demo) and set `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and your numeric `LOCAL_GITHUB_ID`. This opens the seeded demo account. |
| Publish GitHub issues | Set `GITHUB_REPOSITORY=owner/repo` to an approved sandbox. For the seed, set `GITHUB_ORGANIZATION_ID=10000000-0000-4000-8000-000000000002`. Use `GITHUB_TOKEN` or `GITHUB_USE_CLI=true` with a signed-in local GitHub CLI. See [GitHub permissions](docs/github-integration.md). |

## Join the shared Supabase workspace

Supabase dashboard access and ClientLoop membership are separate. To join a running team workspace, you only need the app URL and your GitHub account.

1. Open the team's ClientLoop URL and select **Continue with GitHub**. Finish in the same tab.
2. If you see **Ask a workspace admin to add your account** (403), tell the team admin which GitHub account you used. They can add you using the steps below.
3. Once added, refresh the page. You should see the team's workspace.

<details>
<summary>Maintainer setup for one shared API</summary>

1. Use the team's existing project. Follow [Supabase setup](docs/deployment.md#supabase) for outstanding migrations. Keep demo seeds and automated tests on local databases.
2. Enable [GitHub sign-in](https://supabase.com/docs/guides/auth/social-sign-in/auth-github) using the callback URL shown by Supabase. Allow the [frontend redirect](https://supabase.com/docs/guides/auth/redirect-urls) including its trailing slash. For a local rehearsal use `http://127.0.0.1:5173/`.
3. In the API environment set `APP_MODE=supabase` and `MEMORY_PROVIDER=hindsight`. Get `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` from [Connect](https://supabase.com/docs/guides/api/api-keys). Use the restricted `clientloop_app` TLS connection for `DATABASE_URL`. Set `ALLOWED_ORIGIN` to the frontend origin without a trailing slash. Add the Hindsight and Groq settings above. Leave `LOCAL_PASSWORD` and `LOCAL_GITHUB_ID` unset.
4. Run one API process per shared database. To test on one machine, run only the Uvicorn command from step 2 of local setup, then start the web app in step 3. The Docker API uses local mode.
5. If the project has no workspace yet, sign in and run the [first admin SQL](docs/deployment.md#supabase) once. Add everyone else to that same workspace.

</details>

<details>
<summary>Admin steps to add a teammate to an existing workspace</summary>

After first sign-in, verify the teammate in Supabase **Authentication → Users** and copy their Auth user UUID. In **SQL Editor**, run `select id, name from clientloop.organizations;` and confirm the team's workspace UUID. Replace both UUIDs and the example name below.

~~~sql
insert into clientloop.users (organization_id, auth_user_id, name, email, role)
select '<workspace-uuid>'::uuid, id, 'Alex Dev', email, 'member'
from auth.users
where id = '<auth-user-uuid>'::uuid
  and email is not null and email_confirmed_at is not null
on conflict (auth_user_id) do nothing
returning organization_id, auth_user_id, role;
~~~

One returned row confirms membership. If no row returns, check the Auth UUID, verified email and existing membership. Each account can belong to one workspace. This query leaves existing roles and memberships unchanged.

</details>

## Try the core demo

1. Configure Groq and Hindsight above. In **Memory explorer**, select **Cedar & Co** and choose **Sync pending** again. Check that the records show **Retained**.
2. Open **Compare memory**, select “Dashboard loads slowly again” and choose **Run comparison**. Look for the two earlier complaints and Rahul’s verified fix in the memory-on result.
3. Open **Create or view draft** and inspect the evidence, priority and suggested owner. You can stop at the preview. Approval publishes a real issue to the configured repository.

See [testing and evaluation](docs/testing.md) for recorded results and timing rules, including the follow-up after [issue #2](https://github.com/ACE4AKSHAY/ClientLoop/issues/2).

## Run the tests

For quick checks from the repo root, run `npm.cmd --prefix apps/web test` for the UI and `python scripts/evaluate_rules.py` for the decision rules. Neither needs a database. GitHub Actions runs the backend and web suites on pushes and pull requests.

<details>
<summary>Run the full backend and browser tests locally</summary>

Use a **separate disposable database**. The tests write data. These PowerShell steps use port 55438 so your demo stays on 55437.

1. In a new terminal, start a temporary PostgreSQL container. Wait for it to accept connections.

~~~powershell
docker run --rm -p 127.0.0.1:55438:5432 -e POSTGRES_PASSWORD=disposable postgres:17
~~~

2. In another new PowerShell terminal at the repo root, set these test-only values for that session and run the checks.

~~~powershell
.\.venv\Scripts\Activate.ps1
$env:APP_MODE = "local"
$env:MEMORY_PROVIDER = "local"
$env:LOOP_LIVE = "0"
$env:LOCAL_PASSWORD = [guid]::NewGuid().ToString("N")
$env:MIGRATION_DATABASE_URL = "postgresql://postgres:disposable@127.0.0.1:55438/postgres"
$env:DATABASE_URL = "postgresql://clientloop_app:disposable@127.0.0.1:55438/postgres"
python scripts/migrate.py
python scripts/seed.py
ruff check backend/app backend/tests scripts
python scripts/evaluate_rules.py
Set-Location backend
python -m pytest -q
Set-Location ../apps/web
npm.cmd test
npm.cmd run build
npx.cmd playwright install chromium
npm.cmd run e2e
~~~

3. Close the test shell and press **Ctrl+C** in the temporary database terminal to remove the test container. See [testing details](docs/testing.md) for browser options and live checks.

</details>

## Developer handoff

| Start here | Contents |
| --- | --- |
| [Project status](PROJECT_STATUS.md) and [contributing](CONTRIBUTING.md) | Branches, test evidence and release boundaries |
| [User guide](docs/user-guide.md) | Inbox to verified outcome and demo rehearsal |
| [Architecture](docs/architecture.md) and [decisions](docs/decisions/README.md) | Module boundaries, stack and tradeoffs |
| [API](docs/api-reference.md) and [database](docs/database-design.md) | Endpoint map, migrations, role and tenant model |
| [Agent](docs/agent-workflow.md) and [memory](docs/memory-architecture.md) | Typed graph, recurrence scoring, memory policy and comparison |
| [GitHub](docs/github-integration.md) | Approval, identity mapping and uncertain responses |
| [Testing](docs/testing.md), [security](docs/security.md) and [deployment](docs/deployment.md) | Test DB, live checks, operating limits and hosted setup |
| [Original audit](docs/repository-audit.md) and [milestones](docs/product-requirements.md) | Reference projects, risks and acceptance gates |

The public demo must only use synthetic data. Hosted sign-in requires a configured OAuth provider and an existing membership. See [license status](LICENSE) before redistributing.
