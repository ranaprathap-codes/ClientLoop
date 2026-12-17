# Database design

SQL migrations live in database/migrations. The application uses a private clientloop schema and the limited clientloop_app role. Never run the web app as the schema owner. The migration manager is separate.

Organizations own members, clients, projects and developers. The authenticated subject selects one membership. A transaction-local organization ID scopes reads and writes through row-level policies. Composite foreign keys protect client/project and parent/child links. Feedback text is immutable to the service role. Runs store decisions, evidence references and events. Tickets refer to individual extracted issues and have separate assignments, synchronization and resolution histories. Memories track a source document, time, category and retention state. Audit events are append-only to the app.

A Supabase user requires a matching users.auth_user_id provisioned by a trusted operator. A sign-in alone never grants membership. RLS supplements the API. Its database login is trusted to establish transaction settings and must never be placed on the client.

Migration 20261217044600 adds a per-attempt ID, GitHub author ID and start time to tickets. It leaves existing linked GitHub issues intact. Apply all migrations in order before starting the new API.

Migration 20261217045100 adds entered_at for manual commitments and may_be_remote for memory documents. The backfill uses recorded manual creation events and marks previously retained or failed deliveries.

Migration 20261217123500 marks every remaining pre-upgrade document as possibly remote. An early worker could stop after Hindsight accepted a document while PostgreSQL still showed it as pending. A later edit or provider change could also obscure delivery. The migration preserves content, status and the default of false for new rows. It sends no data to Hindsight.

Record replacement fixes using the database clock after locking the ticket. Both the confirmation check and the ticket view use the same resolution ordering.
