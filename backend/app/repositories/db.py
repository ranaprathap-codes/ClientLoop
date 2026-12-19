from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID, uuid4

from fastapi import HTTPException
from psycopg.errors import UniqueViolation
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


@dataclass(frozen=True)
class Signup:
    name: str
    email: str


def create_workspace(db, subject: UUID, signup: Signup):
    org = uuid4()
    # A concurrent login or invitation can win either unique constraint.
    # The savepoint rolls back both inserts before the caller rereads membership.
    try:
        with db.transaction():
            db.execute("select set_config('clientloop.org',%s,true)", (str(org),))
            db.execute(
                "insert into organizations(id,name,personal_owner) values (%s,%s,%s)",
                (org, f"{signup.name}'s workspace", subject),
            )
            db.execute(
                """insert into users(organization_id,auth_user_id,name,email,role)
                   values (%s,%s,%s,%s,'admin')""",
                (org, subject, signup.name, signup.email),
            )
    except UniqueViolation:
        pass


@contextmanager
def session(subject: UUID, *, signup: Signup | None = None):
    with pool.connection() as db, db.transaction():
        db.execute("set local search_path=clientloop,pg_catalog")
        db.execute("select set_config('clientloop.subject',%s,true)", (str(subject),))
        membership = "select * from users where auth_user_id=%s"
        row = db.execute(membership, (subject,)).fetchone()
        if not row and signup and cfg.signup_enabled:
            create_workspace(db, subject, signup)
            row = db.execute(membership, (subject,)).fetchone()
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
    if not db.execute(
        """select id from agent_runs where id=%s
        and execution_status in ('queued','running') for update""",
        (run_id,),
    ).fetchone():
        raise HTTPException(409, "This analysis is no longer active.")


def audit(db, actor, action, entity, record_id):
    db.execute(
        "insert into audit_logs(organization_id,actor_id,action,entity_type,entity_id) values (%s,%s,%s,%s,%s)",
        (actor.organization_id, actor.id, action, entity, record_id),
    )
