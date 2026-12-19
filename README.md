# ClientLoop

ClientLoop turns a client report into a reviewable engineering ticket. It recalls relevant complaints and technically verified resolutions from Hindsight, checks those sources in PostgreSQL and explains its priority and developer recommendations. An administrator decides whether to publish to GitHub.

## Try the core demo

**Just looking?** Choose **Explore demo** or open [the local read-only demo](http://127.0.0.1:5173/demo). It works with only the web app running. Inspect the Cedar reports, compare saved recommendations and filter seven evidence records without signing in. It uses a fixed synthetic example and makes no calls to the API or AI providers.

For a fresh live run, use the local password and the seeded database with provider keys configured.

1. Open **Memory explorer** and select **Cedar & Co**. On a fresh seed, choose **Sync pending** and check that the source records show **Retained**.
2. Open **Compare memory**. Choose the report beginning “Dashboard loads slowly again” and select **Run comparison**.
3. Inspect the two decisions, expand the draft previews and follow the evidence back to its source. The demo includes two earlier dashboard complaints and Rahul’s verified index fix.
4. Choose **Create or view draft** or open the existing ticket. Inspect the issue, suggested owner and visibility before approving. Use only a team-approved sandbox for synthetic examples.

On a fresh seed the fifth message can retrieve two earlier reports and one verified fix. In a separate live rehearsal, a new message after [issue #2](https://github.com/ACE4AKSHAY/ClientLoop/issues/2) retrieved three earlier complaints and both verified fixes. Priority changed from medium to high. Rahul ranked first on both sides. See [testing and evaluation](docs/testing.md) for the measured results and timeline rules.

## Set up a fresh local workspace

Requires Python 3.12, Node 22.12+ and PostgreSQL 17+ or Docker Compose. These steps assume a new checkout and a free local port 55437. On Windows, run PowerShell in the repository root.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm --prefix apps/web ci
python scripts/init_local.py
~~~

On macOS or Linux, create the environment with python3.12 and activate it with `source .venv/bin/activate`. Keep the generated .env private. The script refuses to replace an existing file. Add the following server settings before starting the API.

| Setting | Use |
| --- | --- |
| GROQ_API_KEY | Required to extract issues. Default model is openai/gpt-oss-120b. |
| HINDSIGHT_URL, HINDSIGHT_API_KEY | Cloud endpoint https://api.hindsight.ai and a project key. Set MEMORY_PROVIDER=hindsight for real memory. |
| LOCAL_PASSWORD | Generated sign-in password. Use it only on this machine. |
| GITHUB_WORKSPACE_SIGNUP | Set true to open signup to GitHub users. Requires SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY. See [workspace access](docs/security.md#github-workspaces). |
| LOCAL_GITHUB_ID | With open signup off, enable one numeric GitHub account locally using the same Supabase settings. |
| GITHUB_REPOSITORY | Optional sandbox in owner/repo format. |
| GITHUB_ORGANIZATION_ID | For the local seed only, use 10000000-0000-4000-8000-000000000002. |
| GITHUB_USE_CLI | Set true for a local, signed-in gh CLI. Alternatively set GITHUB_TOKEN for the server. |

Start the local database and backend. If using an existing local PostgreSQL instance, skip the Docker command and set both database URLs in .env for a dedicated empty database. The migration URL needs permission to create a role. The application URL must use clientloop_app with a separate password.

~~~sh
docker compose up -d --wait db
python scripts/migrate.py
python scripts/seed.py
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
~~~

In a second terminal, run `npm --prefix apps/web run dev`. Open [the workspace](http://127.0.0.1:5173) and enter LOCAL_PASSWORD. [Interactive API docs](http://127.0.0.1:8000/docs) are available while the API runs. The local lexical adapter supports isolated development. It does not demonstrate Hindsight and has no reflection capability. No model responses are fabricated when a key is missing.

## GitHub workspaces

The local password opens the seeded demo. **Continue with GitHub** opens an existing membership or creates an empty workspace for an eligible new account. Add your first client, then a project and feedback. Sign out and sign back in to return to your own records. GitHub sign-in does not connect a repository.

For a local upgrade, run `python scripts/migrate.py`, then restart the API and web app. With Compose run `docker compose up --build -d api`. Set `GITHUB_WORKSPACE_SIGNUP=true` on the API to allow all verified GitHub users. The default keeps hosted access invitation-only. Workspace data is separate, but AI calls use the server's shared provider accounts.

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

Use only synthetic data for public demonstrations. See [license status](LICENSE) before redistributing.
