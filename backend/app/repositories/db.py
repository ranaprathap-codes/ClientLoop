from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.core.config import cfg

pool = ConnectionPool(
    cfg.database_url,
    min_size=0,
    max_size=8,
    open=False,
    timeout=10,
    kwargs={"row_factory": dict_row, "prepare_threshold": None, "connect_timeout": 8},
)


@dataclass(frozen=True)
class Actor:
    id: UUID
    organization_id: UUID
    auth_user_id: UUID
    name: str
    email: str
    role: str


@contextmanager
def session(subject: UUID):
    with pool.connection() as db, db.transaction():
        db.execute("set local search_path=clientloop,pg_catalog")
        db.execute("select set_config('clientloop.subject',%s,true)", (str(subject),))
        row = db.execute("select * from users where auth_user_id=%s", (subject,)).fetchone()
        if not row:
            raise HTTPException(403, "Ask a workspace admin to add your account.")
        actor = Actor(**row)
        db.execute("select set_config('clientloop.org',%s,true)", (str(actor.organization_id),))
        yield db, actor


def one(db, query, *args):
    row = db.execute(query, args).fetchone()
    if not row:
        raise HTTPException(404, "Record not found in this workspace.")
    return row


def lock_active_run(db, run_id):
    # Recovery and the old worker must never both own a write to the same run.
    run = db.execute(
        """select feedback_id,actor_id,memory_mode from agent_runs where id=%s
        and execution_status in ('queued','running') for update""",
        (run_id,),
    ).fetchone()
    if not run:
        raise HTTPException(409, "This analysis is no longer active.")
    return run


def audit(db, actor, action, entity, record_id):
    db.execute(
        "insert into audit_logs(organization_id,actor_id,action,entity_type,entity_id) values (%s,%s,%s,%s,%s)",
        (actor.organization_id, actor.id, action, entity, record_id),
    )
