import re
from uuid import UUID

import httpx
from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app.agents.extraction.service import minimize
from app.core.config import cfg
from app.memory.hindsight.client import Hindsight
from app.repositories.db import audit, lock_active_run, one, session


def destination(db, config, m):
    if m["category"] == "shared":
        return one(db, "select shared_bank_id from organizations")["shared_bank_id"]
    return config["memory_bank_id"]


def settings(db, cid, *, writing=False):
    # A disable cannot commit while this transaction is sending a batch.
    lock = " for share of m" if writing else ""
    return one(
        db,
        "select c.memory_bank_id,m.* from memory_settings m join clients c on c.id=m.client_id where c.id=%s"
        + lock,
        cid,
    )


def stage(db, f, kind, source, content, meta, when=None, *, insert_only=False):
    if not settings(db, f["client_id"], writing=True)["enabled"]:
        return None
    clean = minimize(content)[:1800]
    if not clean.strip():
        return None
    conflict = (
        "nothing"
        if insert_only
        else """update set content=excluded.content,metadata=excluded.metadata,
       occurred_at=case when memories.content=excluded.content then memories.occurred_at else excluded.occurred_at end,
       status=case when memories.content=excluded.content then memories.status else 'pending' end"""
    )
    return db.execute(
        """insert into memories(organization_id,client_id,project_id,feedback_id,source_id,category,content,metadata,occurred_at)
       values (%s,%s,%s,%s,%s,%s,%s,%s,%s)
       on conflict(organization_id,category,source_id) do """
        + conflict
        + " returning *",
        (
            f["organization_id"],
            f["client_id"],
            f["project_id"],
            f["id"],
            source,
            kind,
            clean,
            Jsonb(meta),
            when or f["submitted_at"],
        ),
    ).fetchone()


def stage_promise(db, feedback, promise, metadata):
    text = promise["description"]
    deadline = promise["deadline"]
    if deadline and deadline.isoformat() not in text:
        text += " · Due " + deadline.isoformat()
    return stage(db, feedback, "promise", promise["id"], text, metadata, promise["entered_at"])


def pending(db, actor, cid, status, run_id, resolution_id, manual, ids=None):
    feedback_id = None
    if run_id is not None:
        run = lock_active_run(db, run_id)
        if run["actor_id"] != actor.id or not run["memory_mode"]:
            raise HTTPException(403, "This analysis cannot deliver memory.")
        feedback_id = run["feedback_id"]
    elif actor.role != "admin":
        raise HTTPException(403, "Workspace admin required.")
    config = settings(db, cid, writing=True)
    if not config["enabled"]:
        if manual:
            raise HTTPException(409, "Memory disabled for this client.")
        return config, []
    # Apply the same scope before reserving a batch and again before delivery.
    docs = db.execute(
        """select * from memories where client_id=%s and status<>%s and status<>'retained'
        and created_at > now()-make_interval(days=>%s)
        and (%s or (category='resolution' and source_id=%s)
             or (feedback_id=%s and category in ('feedback','preference','requirement','decision','promise')
                 and not (metadata @> '{"reviewed":true}')))
        and (%s::uuid[] is null or (id=any(%s::uuid[]) and may_be_remote))
        order by occurred_at,id limit 10 for update skip locked""",
        (cid, status, config["retention_days"], manual, resolution_id, feedback_id, ids, ids),
    ).fetchall()
    return config, docs


def sync(subject, cid, *, run_id=None, resolution_id=None, manual=False):
    """Only an explicit manual sync can select the entire client backlog."""
    if sum((run_id is not None, resolution_id is not None, manual)) != 1:
        raise ValueError("Choose exactly one delivery source.")
    status = "retained" if cfg.memory_provider == "hindsight" else "local"
    ids = None
    if status == "retained":
        with session(subject) as (db, a):
            _, docs = pending(db, a, cid, status, run_id, resolution_id, manual)
            ids = [d["id"] for d in docs]
            if ids:
                db.execute(
                    "update memories set may_be_remote=true where id=any(%s::uuid[])", (ids,)
                )
    # The marker survives a crash. Re-check policy, scope and existence before sending.
    with session(subject) as (db, a):
        config, docs = pending(db, a, cid, status, run_id, resolution_id, manual, ids)
        if manual:
            audit(db, a, "synced", "client", cid)
        return deliver(db, config, docs, status)


def deliver(db, config, docs, status):
    failed = 0
    for m in docs:
        try:
            if status == "retained":
                remote = Hindsight(destination(db, config, m))
                remote.retain(m)
            db.execute(
                "update memories set status=%s,last_error=null where id=%s", (status, m["id"])
            )
        except (httpx.HTTPError, ValueError, RuntimeError) as e:
            db.execute(
                "update memories set status='failed',last_error=%s where id=%s",
                (type(e).__name__, m["id"]),
            )
            failed += 1
    return {"provider": cfg.memory_provider, "saved": len(docs) - failed, "failed": failed}


def recall(db, cid, project, query, exclude=None, reflect=False, *, as_of=None):
    config = settings(db, cid)
    if not config["enabled"]:
        raise HTTPException(409, "Memory disabled for this client.")
    one(db, "select id from projects where client_id=%s and id=%s", cid, project)
    base = """select m.* from memories m where m.client_id=%s and m.project_id=%s
          and m.feedback_id is distinct from %s and m.created_at>now()-make_interval(days=>%s)
          and (m.category<>'promise' or exists(select 1 from client_promises p where p.id=m.source_id and p.status='pending'))
          and (m.category<>'resolution' or exists(select 1 from resolutions r where r.id=m.source_id and r.verified))"""
    args = (cid, project, exclude, config["retention_days"])
    base += " and m.category <> 'shared'"
    if as_of is not None:
        base += """ and m.occurred_at < %s
          and (m.category<>'resolution' or exists(
              select 1 from resolutions r where r.id=m.source_id and r.verified_at < %s))"""
        args += (as_of, as_of)
    query = minimize(query)
    return search(db, base, args, config["memory_bank_id"], project, query, reflect)


def shared(db, query):
    """Search only reviewed engineering notes, never customer documents."""
    org = one(db, "select id,shared_bank_id from organizations")
    base = """select m.id,m.content,m.occurred_at,m.category from memories m
            where m.category='shared' and exists(
            select 1 from memory_settings s where s.client_id=m.client_id
            and s.enabled and m.created_at>now()-make_interval(days=>s.retention_days))
            and exists(select 1 from resolutions r where r.id=m.source_id and r.verified)"""
    return search(db, base, (), org["shared_bank_id"], org["id"], minimize(query), False)


def search(db, base, args, bank, project, query, reflect):
    if cfg.memory_provider == "local":
        if reflect:
            raise HTTPException(409, "Reflection requires Hindsight.")
        rows = db.execute(
            base + " and status in ('local','retained') order by occurred_at desc limit 60", args
        ).fetchall()
        terms = set(re.findall(r"\w{4,}", query.lower()))
        docs = [m for m in rows if terms.intersection(re.findall(r"\w{4,}", m["content"].lower()))]
        return docs[:8], None
    if not db.execute(base + " and m.status='retained' limit 1", args).fetchone():
        return [], None
    provider = Hindsight(bank)
    facts, answer = provider.query(project, query, reflect)
    refs = []
    for fact in facts:
        try:
            ref = UUID(str(fact.get("document_id"))) if isinstance(fact, dict) else None
        except ValueError:
            ref = None
        if ref is None:
            # Keep usable source links but never show a synthesis with missing provenance.
            answer = None
            continue
        if ref not in refs:
            refs.append(ref)
    if not refs:
        return [], None
    rows = db.execute(base + " and m.status='retained' and m.id=any(%s)", (*args, refs)).fetchall()
    rows.sort(key=lambda r: refs.index(r["id"]))
    return rows[:8], answer if len(rows) == len(refs) and len(rows) <= 8 else None


def forget(db, cid, mid):
    c = settings(db, cid)
    row = one(db, "select * from memories where client_id=%s and id=%s for update", cid, mid)
    if row["may_be_remote"] or row["status"] == "retained":
        Hindsight(destination(db, c, row)).remove(mid)
    db.execute("delete from memories where id=%s", (mid,))
