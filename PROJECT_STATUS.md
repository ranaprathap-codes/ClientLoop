# ClientLoop delivery log

## Current handoff

**Explore demo** opens `/demo` without authentication. Visitors can inspect a fixed synthetic example with four reports, a saved comparison and seven sources. This preview works with the backend offline. Use **Exit demo** to return to the app. The local password still opens the original editable demo for live comparisons.

GitHub sign-in opens the account's existing membership or creates an empty personal workspace when [signup is enabled](docs/security.md#github-workspaces). Apply migration 20261219161520 before using this API. Keep signup off for invitation-only hosting.

On the branch based on upstream main, Ruff, 48 backend tests, 11 decision cases, three frontend tests, the production build and eight browser tests passed. The suite simulates Supabase Auth and uses a disposable PostgreSQL database to test two accounts, concurrent sign-ins, existing team roles and demo isolation.

The local fork also passed a real GitHub and Supabase sign-in check in Chrome. The first login opened an empty workspace. After sign-out, the guest demo showed the recorded comparison. The second login returned the same workspace ID. The seeded workspace retained all eight reports. A second live account and hosted redirects remain untested.

The local workspace uses PostgreSQL, Groq, Hindsight and one GitHub sandbox. GitHub sign-in is supported through Supabase, with a password fallback for local demos. Hosted mode defaults to invitation-only access. The Supabase database is provisioned separately. No frontend or API has been deployed. Follow [the walkthrough](docs/user-guide.md), [test report](docs/testing.md) and [release checklist](docs/deployment.md).

The local acceptance run covers two real GitHub issues, one real assignment and later use of both verified synthetic fixes. The team still needs to choose licensing terms. Provider cleanup is manual. Production-scale jobs and broad accuracy studies remain outside the verified demo. For a file-by-file change list use `git diff --name-status 1e60b91...HEAD`. Use `git log --first-parent --oneline` to inspect the branch merges.

## Phase history

Baseline 1e60b91. Track work on develop. The teammate's main branch is the upstream source. See docs/product-requirements.md for phase gates.

* Audit complete. Preserved the existing package tree and contributor credits. Added the architecture, risk register and branch plan in docs. Supabase project created, database confirmed empty before migration. No live application evidence yet.

* Foundation • database/migrations, scripts/migrate.py, backend/app and workflow. Applied core SQL locally twice and once in hosted Supabase (18 app tables, no security advisor findings). Ruff and two authentication and RLS tests passed on a separate PostgreSQL database. Supabase OAuth still needs provider setup.

* Intake • schemas/intake, endpoints/intake and agents/extraction. Five tests passed. A real Groq extraction classified the dashboard bug but initially missed a promise. Clarified the quote instruction and verified one commitment on a repeat run. Browser inbox follows on the dashboard branch.

* Memory • memory/service, memory/hindsight and API. Seven tests passed. Live synthetic Hindsight retain, recall and reflection returned matching document IDs. Removed the document and temporary bank. First two branches passed GitHub CI. Retention is independent of ticket publication.

* Workflow • workflows, agents, runs endpoint. Nine tests passed including decision rules, memory-off path, repeated processing and paired extraction. The timing and scoring assumptions are documented in docs/agent-workflow.md.

* GitHub • integration client, ticket endpoints, local seed. Ten tests passed. Fixed cold-bank retrieval and UUID redaction during live QA. The real API created issue #1 on ACE4AKSHAY/ClientLoop. A second approval returned the same ID and sync confirmed open with one remote issue. Synthetic Rahul has no GitHub identity, so issue #1 was left unassigned.

* Client intelligence • outcomes, settings, seed and tests. Eleven tests passed including future recall and confirmation gates. Live demo retained Rahul’s verified fix, then the fifth report returned two matching complaints, one resolution and a possible regression. One paired run used 1,264 shared tokens and returned 0 versus 5 documents. Both recommended high priority and Rahul, with ranking confidence 0.51 versus 0.97. This is an example, not a benchmark.

* Dashboard • apps/web and browser CI. Production build, three Vitest checks and a real Playwright run passed with a separate local database, local lexical memory and live Groq. Checked desktop 1536x1024, 1366x900 and mobile 390x844. Verified navigation, evidence, creation, intake, draft, filtering and timeline. Cloud login still needs OAuth configuration.

* Testing • Added contract tests, scripts/evaluate.py, scripts/init_local.py, setup and operator docs, deployment manifests and a Docker Compose CI job. Seventeen backend tests, three frontend tests, the production build and live Groq browser test passed locally. A fresh database reproduced two matching reports, one verified fix and the medium to high priority change with real Hindsight. Docker is unavailable on the Windows host. Check the Backend workflow for the Linux Compose result.

* Review fixes • Addressed the ten original CodeRabbit threads in the approval flow, GitHub recovery, confirmation, claim and edit forms, DB commit scope, request limits, proxy configuration and single-process job recovery. Local checks passed with 24 Python tests, 3 Vitest checks, 2 Chrome scenarios and the production build. The proxy setting needs verification on the actual hosting network. No deployment performed.

* Memory timeline • Filtered later records and verification times, added reviewed quotes and separate shared lessons, attachment references and reopened status. Passed 27 backend tests, 11 labelled decision cases and both Chrome scenarios including live extraction. Issue #2 was assigned and repeat approval returned the same URL. A later report retrieved both verified synthetic fixes and three matching reports. See docs/testing.md.

* Workspace • Added the latest comparison link, date warning on older analyses, direct fix-to-ticket links and plain-text issue previews with section headings. Stopped refetching all nine lists when a saved run opens. Verified desktop and 390 px mobile views, issue #2 navigation, the production build, three Vitest and three Chrome checks.

* GitHub login • Optional local GitHub sign-in and tab-scoped PKCE with a separate hosted membership path. Added tests for wrong account, profile data, anonymous sessions, hosted password denial and login redirect. Local checks passed with 28 pytest, three Vitest, four Chrome scenarios including live Groq and the production build. Provider registration and interactive consent are environment-specific.

* Release handoff • Updated setup, demo rehearsal, credential boundaries, test report and hosting checklist. The deliverable is source and local verification only. The hosting operator owns public deployment, final HTTPS redirects, membership provisioning and proxy validation.

* Workspace loading • Added GET /workspace and a small ticket projection. Existing detail routes remain available. Verified shared fields on the live local demo, one identity lookup and cross-organization isolation. Local checks passed with 29 Python tests, three Vitest, four Chrome scenarios including live Groq, Ruff and the production build. No schema change.

* Evidence checks • Corrected manual commitment timestamps and deadlines, withheld unsupported reflection summaries, applied disabled policy to shared search and cleared stale search results. Fixed private assignee display. Verified 32 backend tests, 11 labelled rules, 3 Vitest, 4 Chrome scenarios in both isolated and live extraction modes, plus the production build. No migration or new provider required.

* Reflection sources • Restricted Hindsight reflection to facts with document references and withheld generated text if it cites an untracked model or directive. Ruff and 33 Python tests passed. The live integration returned a source-backed answer naming Rahul and the index, with two verified resolutions and four reports. This is advisory and never changes the verified record.

* CI runtime • Pinned the GitHub-maintained checkout and runtime installers by release commit and disabled Git credential persistence. Verified the feature branch on GitHub using PostgreSQL, Docker Compose and the web browser suite. All three jobs passed with zero annotations. Application versions and deployment configuration are unchanged.

* Sign-in return • Completed real GitHub and Supabase sign-in on loopback. Confirmed logout, protected route access, the independent local password and return to the same comparison after signing in again. A browser regression test failed before the fix and passed afterward. The production build, 3 Vitest checks and all 4 Chrome scenarios passed. No callback changes or hosted privileges were needed.

* Review recovery • Added migration 20261217044600. Recheck GitHub visibility, verify publication evidence, unlock confirmed rejections and audit manual recovery of unconfirmed attempts. Also refresh reopened run details once and anchor the interrupted job fixture to server boot. Local checks passed with 35 Python tests, Ruff, 3 Vitest tests, 4 Chrome scenarios and a production build. Recovery and rejection tests use isolated responses. No further issue was published.

* Review memory • Added migration 20261217045100 for manual promise times and remote delivery history. Bound reopenings to earlier observations, order replacement fixes after locking the ticket, protect reviewed notes and serialize policy changes with active sends. Local checks passed with 39 Python tests, 11 rule cases, 3 Vitest tests, 4 Chrome scenarios including live Groq, Ruff and a production build. Both new migrations were applied locally and rerun without changing the record counts. Live Hindsight returned both verified fixes. The hosting developer must apply the two new migrations before running the new code there.

* Durable delivery • Committed remote delivery markers before provider calls, staged verified fixes under a policy lock and prevented recovered workers from making stale writes. Added crash, policy and stale-worker regressions. Ruff and 42 Python tests passed on disposable PostgreSQL. No schema changes.

* Review controls • Bound the internal, public and private audiences, rechecked the reservation under lock before dispatch, added an upgrade procedure for legacy tickets and kept the verified publisher lookup mandatory. Fixed route recovery, stale refresh responses, saved draft text and failed approval messages. Local verification passed 42 Python tests, Ruff, 11 rule cases, 3 Vitest tests, 6 Chrome scenarios including live Groq and the production build. A rolled-back database rehearsal verified legacy marker recovery. No new GitHub issue, database migration or deployment.
