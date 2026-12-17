# Tests and evaluation

Use Python 3.12 and Node 22.12+. API and browser tests create data. Point the test process at a separate disposable local PostgreSQL database. Generate a LOCAL_PASSWORD of at least 16 characters and use the restricted clientloop_app login. If sharing a PostgreSQL cluster with your local demo, use the same role password in both URLs. The local migration sets that role's password.

## Commands

Activate the environment and install the backend requirements. In a dedicated shell set DATABASE_URL and MIGRATION_DATABASE_URL for the disposable database and LOCAL_PASSWORD for the test process. Set APP_MODE to local. The CI workflows contain full isolated examples.

~~~powershell
python scripts/migrate.py
python scripts/seed.py
Set-Location backend
ruff check app tests
python -m pytest -q
Set-Location ../apps/web
npm ci
npm test
npm run build
npx playwright install chromium
npm run e2e
Set-Location ../..
~~~

Playwright starts a temporary API on 8100 and previews the production build on 5174. Set LOOP_CHROME=chrome to use installed Chrome. The default browser test submits only synthetic data and never publishes. Set LOOP_LIVE=1 and configure GROQ_API_KEY to exercise real extraction. Browser tests use isolated local memory. Check Hindsight separately using the demo.

The Backend workflow also runs a Docker Compose smoke test on a fresh GitHub runner. It generates disposable settings, builds the image, migrates a new volume, seeds it and checks API health. Running the tests never requires access to a teammate's database or provider credentials.

## Current test set

The legacy deletion test replays the upgrade SQL inside a rolled-back transaction. For both pending and local records it checks that missing Hindsight credentials leave the ledger intact, a retry removes the original document before resync, and a new local note can still be deleted offline.

The delivery tests run both analysis and comparison as a workspace member. A simulated Hindsight client receives only the current report. An unrelated report and a shared lesson stay pending without a delivery flag until an administrator syncs. Separate tests cover verification while a lesson is staged, a reviewed quote during reanalysis and disabled memory between selection and delivery.

Run the commands above on a disposable database. The memory fixes passed 47 backend tests, three Vitest tests and six Chrome scenarios. Browser coverage includes saving an exact client requirement, syncing and retrieving it, clearing stale results, a failed refresh after a successful edit, a mobile comparison with source navigation and a simulated GitHub PKCE round trip that restores a saved comparison. The test checks the fixed callback URL, drops query and fragment data and verifies a later visit to Overview stays there. A separate local rehearsal with real GitHub and Supabase confirmed sign-in, sign-out, a protected link prompting for sign-in, return to the exact comparison and the local password fallback. Check hosted consent and membership again against the destination environment. The authorization tests use simulated identity responses. CI also runs the decision fixtures and a Docker Compose health check.

The dashboard uses one GET /workspace request. A contract test counts one simulated Supabase identity check, verifies ticket summaries omit bodies and checks workspace isolation and missing membership. The Chrome scenario checks the initial request count. On the local eight-report database, five warm reads had a median of 11.4 ms and returned 15,173 bytes, compared with 27.3 ms and 24,496 bytes for the previous nine parallel calls. The comparison checked all shared fields. Production latency is unmeasured.

A separate local FastAPI TestClient rehearsal used hosted mode with the existing Supabase database and its restricted TLS connection. The health check and public configuration passed. All 18 application tables had row-level policies. Unauthenticated requests for workspace data, profile, feedback and tickets returned 401. The local password route returned 404 in hosted mode. No hosted service was started. The subsequent real GitHub consent test used the local workspace. The hosted rehearsal used the core schema. Apply [all outstanding migrations](deployment.md#supabase) before the hosting developer checks membership and redirects.

In a live Hindsight follow-up, “Who fixed slow order totals and how?” returned eight current ledger records including two verified resolutions. Filtering reflection to world and experience facts produced an advisory answer backed by five facts from two documents. The provider may return different results on later calls. A separate contract test checks that untracked sources suppress the answer.

## API rollback checks

Use a disposable database with all current migrations. Keep this release's tests and migration files while testing the candidate's backend/app. From backend, run the following command.

~~~powershell
python -m pytest -q -k "member_run or verify_before_reuse or verbatim_categories_and_review or legacy_delete_before_resync"
~~~

Require all six cases to pass. A rehearsal with the previous API (`7eb32ff`) failed four delivery cases even with the upgraded database. The scoped API passed all six. The two deletion cases also passed with the previous API, so testing deletion alone would have missed the rollback risk.

## Review regression checks

A disposable database covers stale visibility, rejected and uncertain posts, author and body matching, delayed resolution transactions, reopened issue chronology, manual promises made while memory is disabled, reviewed quotes, deletion after switching providers and policy locking. An interrupted delivery test rolls back the send transaction after simulated provider acceptance and confirms deletion still reaches the provider. Separate checks disable memory before delivery and resume an interrupted worker. Browser tests check a completed run refreshes the workspace once, delayed responses cannot replace newer lists, and failed approvals preserve the original error even when the refresh fails. A simulated GitHub callback followed by a failed first read preserves the comparison URL on reload. The GitHub failure simulations publish nothing.

An upgrade rehearsal used an isolated database and simulated repository responses to check the legacy publication query, one-time metadata repair and old issue marker. The test transaction was rolled back.

The two additional migrations ran twice on the existing local demo. All eight reports, ten memories, four tickets and three resolutions remained. All ten retained documents kept the remote flag. A live GitHub metadata read identified the public sandbox. A fresh Hindsight query returned both verified fixes, including the one linked to issue #2.

## Initial baseline

* Local and hosted migrations created 18 application tables. The local migration and seed ran twice. The restricted hosted role connected through the Supabase session pooler. OAuth sign-in is a separate check.
* 17 Python tests covered membership, RLS, client/project validation, source integrity, strict extraction, decisions, retention retries, duplicate publication and reuse. Supabase session validation and GitHub recovery use test transports.
* Three Vitest tests passed. Chrome Playwright registered a client, project and developer, submitted synthetic feedback, ran Groq extraction, opened the issue preview and filtered the mobile inbox. Desktop and mobile were inspected at 1536 × 1024 and 390 × 844.
* A temporary live Hindsight bank returned matching source IDs on recall and reflection. The test document and bank were removed. One real synthetic GitHub issue was approved in a sandbox. A second approval returned its original ID. Sync confirmed open.

## Memory experiment

Run python scripts/evaluate.py against the running local demo after comparing Cedar's fifth report. The script reads the latest completed paired decision without new inference or publication.

One recorded run of openai/gpt-oss-120b used 1,291 shared Groq tokens and took 3,774 ms in total. Results can vary.

| Observation | Memory off | Memory on |
| --- | --- | --- |
| Classification | dashboard bug | dashboard bug |
| Documents | 0 | 5 |
| Matching reports | 0 | 2 |
| Verified fixes | 0 | 1 |
| Recurrence | New | Possible regression |
| Priority | Medium | High |
| Developer | Rahul | Rahul |
| Ranking score | 51% | 92% |
| Decision time | 1,468 ms | 3,737 ms |

The seed labels are explicit in scripts/evaluate.py. For the fifth Cedar report the expected sources are reports one and four, the fix for report one, the preference in message two and the promise in message three. The recorded comparison returned those five distinct category and source pairs, with no extra pair. The recurrence matcher selected both labelled reports and no unrelated reports. Both precision and recall were 1.0 on this one case. The category, confirmed client and project, and memory-on priority matched the fixture. Repeating migration and seeding twice on a separate empty database reproduced the medium-to-high change after a fresh live sync and comparison.

Both paths share one validated extraction. Ranking scores are heuristics. This one example cannot establish general accuracy or developer acceptance. Client selection is confirmed by a person. GitHub testing produced one issue from two approvals of the same ticket. This checks idempotence for one sequence. The token count excludes Hindsight's internal work and cannot establish dollar cost.

## Chronology and second verification

The earlier five-document result above predates the timeline gate. In the original sandbox, technical verification came after report five. Replaying that report with the gate yielded two prior complaints and no eligible fixes. The fresh seed places verification six hours after its first report, before report five.

A second approved synthetic ticket was [published and assigned](https://github.com/ACE4AKSHAY/ClientLoop/issues/2). Repeating the approval returned the same issue number. The team recorded a technical verification on a local synthetic dataset. No client confirmation was assumed. Run `python scripts/check_demo_query.py` against local PostgreSQL to check equal totals before and after an index on a temporary table of 200,000 orders. This measures a fictional query only.

A sixth Cedar message was submitted after both technical verifications. Its saved comparison used one Groq extraction (1,426 tokens, 5,957 ms overall). The message, priority labels and seven expected sources are synthetic. Reproduce the scoring with `python scripts/evaluate.py`. It selects external reference `synthetic-post-verification-2` if present, otherwise the original seeded fifth message. The sixth report expects the five source pairs above plus report five and its verified resolution.

| Measured | Off | Hindsight on |
| --- | --- | --- |
| Documents / matching reports / verified fixes | 0 / 0 / 0 | 7 / 3 / 2 |
| Recurrence / priority | New / medium | Possible regression / high |
| Top recommendation / rule score | Rahul / 51% | Rahul / 92% |
| Ticket sections / decision time | 5 / 1,257 ms | 5 / 2,784 ms |

All seven expected source pairs and all three report IDs matched, with no extras on that run. Both decisions classified a bug. Two published tickets remained two issues after repeat approval. A real collaborator was assigned separately from the fictional recommendation. There is no measured developer acceptance rate. Do not extrapolate accuracy or billing from this rehearsal.

Run `python scripts/evaluate_rules.py` without a database or API keys. Eleven fixed cases check classification and priority. Four labelled repeats were found with zero false positives or misses. Here a repeat means recurring, recurring unresolved, reopened or possible regression. Exact duplicates have a separate action. This measures the rules given fixtures, independent of retrieval.
