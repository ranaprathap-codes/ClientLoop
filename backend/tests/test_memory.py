import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi import HTTPException
from test_graph import issue
from test_intake import records

from app.core.config import cfg
from app.main import app
from app.memory import service
from app.memory.hindsight.client import Hindsight
from app.repositories.db import session
from app.security.auth import LOCAL_SUBJECT, identity
from app.workflows.graphs import triage


def test_scope_and_delete(api, db, monkeypatch):
    conn, _ = db
    first, other = records(api), records(api)
    f = api.post(
        "/api/v1/feedback", json={**first, "original_content": "slow dashboard", "confirmed": True}
    ).json()
    row = conn.execute("select * from feedback where id=%s", (f["id"],)).fetchone()
    with session(LOCAL_SUBJECT) as (writer, _):
        doc = service.stage(writer, row, "feedback", row["id"], "slow dashboard", {})
    assert service.sync(LOCAL_SUBJECT, row["client_id"], manual=True)["saved"] == 1
    assert (
        service.recall(conn, row["client_id"], row["project_id"], "dashboard")[0][0]["source_id"]
        == row["id"]
    )
    assert not service.recall(conn, row["client_id"], row["project_id"], "dashboard", row["id"])[0]
    monkeypatch.setattr(cfg, "memory_provider", "hindsight")
    monkeypatch.setattr(cfg, "hindsight_api_key", "unit")
    monkeypatch.setattr(Hindsight, "query", lambda *args: ([{"document_id": str(doc["id"])}], None))
    conn.execute("update memories set status='retained' where id=%s", (doc["id"],))
    assert not service.recall(conn, other["client_id"], other["project_id"], "dashboard")[0]
    monkeypatch.setattr(Hindsight, "remove", lambda *args: None)
    service.forget(conn, row["client_id"], doc["id"])
    assert not service.recall(conn, row["client_id"], row["project_id"], "dashboard")[0]


def test_disabled(api, db):
    conn, _ = db
    ids = records(api)
    api.patch("/api/v1/clients/" + ids["client_id"] + "/memory/settings", json={"enabled": False})
    with pytest.raises(HTTPException):
        service.recall(conn, ids["client_id"], ids["project_id"], "test")


@pytest.mark.parametrize("status", ["pending", "local"])
def test_legacy_delete_before_resync(api, db, monkeypatch, status):
    conn, _ = db
    ids = records(api)
    report = api.post(
        "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": "Use email."}
    ).json()
    row = conn.execute("select * from feedback where id=%s", (report["id"],)).fetchone()
    migration = (
        Path(__file__).resolve().parents[2]
        / "database/migrations/20261217123500_legacy_memory_deletion.sql"
    )
    with conn.transaction(force_rollback=True):
        old = service.stage(conn, row, "feedback", row["id"], "Use email.", {})
        conn.execute("update memories set status=%s where id=%s", (status, old["id"]))
        conn.execute(migration.read_text(encoding="utf8"))

        monkeypatch.setattr(cfg, "hindsight_api_key", "")
        with pytest.raises(RuntimeError, match="Hindsight key missing"):
            service.forget(conn, row["client_id"], old["id"])
        saved = conn.execute("select * from memories where id=%s", (old["id"],)).fetchone()
        assert saved["status"] == status and saved["may_be_remote"]

        # A new local note still needs no provider, even after the upgrade.
        new = service.stage(conn, row, "preference", row["id"], "Use email.", {})
        service.forget(conn, row["client_id"], new["id"])
        removed = []
        monkeypatch.setattr(cfg, "hindsight_api_key", "unit")
        monkeypatch.setattr(Hindsight, "remove", lambda self, mid: removed.append(mid))
        service.forget(conn, row["client_id"], old["id"])
        assert removed == [old["id"]]
        assert not conn.execute(
            "select 1 from memories where client_id=%s", (row["client_id"],)
        ).fetchone()


def test_interrupted_send_keeps_remote_deletion_obligation(api, monkeypatch):
    ids = records(api)
    cid = ids["client_id"]
    base = f"/api/v1/clients/{cid}/memory"
    f = api.post(
        "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": "Use email."}
    ).json()
    mid = api.post(
        base + "/notes",
        json={
            "feedback_id": f["id"],
            "category": "preference",
            "content": "Use email.",
            "reviewed": True,
        },
    ).json()["id"]
    monkeypatch.setattr(cfg, "memory_provider", "hindsight")
    monkeypatch.setattr(cfg, "hindsight_api_key", "unit")
    remote = set()

    class Interrupted(Exception):
        pass

    def deliver(self, doc):
        remote.add(str(doc["id"]))
        raise Interrupted

    monkeypatch.setattr(Hindsight, "retain", deliver)
    monkeypatch.setattr(Hindsight, "remove", lambda self, doc: remote.remove(str(doc)))
    with pytest.raises(Interrupted):
        service.sync(LOCAL_SUBJECT, cid, manual=True)
    row = api.get(base).json()["documents"][0]
    assert remote == {mid} and row["status"] == "pending" and row["may_be_remote"]
    monkeypatch.setattr(cfg, "memory_provider", "local")
    api.delete(base + "/" + mid).raise_for_status()
    assert not remote


def test_sync_requires_one_explicit_source():
    for options in (
        {},
        {"run_id": uuid4(), "manual": True},
        {"run_id": uuid4(), "resolution_id": uuid4()},
    ):
        with pytest.raises(ValueError, match="exactly one"):
            service.sync(LOCAL_SUBJECT, uuid4(), **options)


@pytest.mark.parametrize("compare", [False, True])
def test_member_run_leaves_shared_and_other_feedback_for_admin_sync(api, monkeypatch, compare):
    ids = records(api)
    base = f"/api/v1/clients/{ids['client_id']}/memory"
    member = uuid4()
    with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"]) as db:
        db.execute(
            """insert into clientloop.users(organization_id,auth_user_id,name,email,role)
               values(%s,%s,'Member','member@example.test','member')""",
            (api.get("/api/v1/me").json()["organization_id"], member),
        )

    def report(text):
        return api.post(
            "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": text}
        ).json()["id"]

    other, current = report("Late invoices"), report("Slow dashboard")
    with session(LOCAL_SUBJECT) as (db, _):
        earlier = db.execute("select * from feedback where id=%s", (other,)).fetchone()
        row = db.execute("select * from feedback where id=%s", (current,)).fetchone()
        service.stage(db, earlier, "feedback", earlier["id"], "Late invoices", {})
        service.stage(db, row, "shared", uuid4(), "Check query plans.", {"reviewed": True})

    sent = []
    monkeypatch.setattr(cfg, "memory_provider", "hindsight")
    monkeypatch.setattr(cfg, "hindsight_api_key", "unit")
    monkeypatch.setattr(Hindsight, "retain", lambda self, m: sent.append(str(m["id"])))
    monkeypatch.setattr(triage, "extract", lambda _: ([issue], 20))
    with monkeypatch.context() as auth:
        auth.setitem(app.dependency_overrides, identity, lambda: member)
        assert api.post(base + "/sync").status_code == 403
        job = api.post(f"/api/v1/feedback/{current}/process", json={"compare": compare}).json()
        assert api.get("/api/v1/agent-runs/" + job["id"]).json()["execution_status"] == "complete"

    docs = api.get(base).json()["documents"]
    own = next(d for d in docs if d["feedback_id"] == current and d["category"] == "feedback")
    assert sent == [own["id"]]
    staged = [d for d in docs if d["id"] != own["id"]]
    assert len(staged) == 2 and all(
        d["status"] == "pending" and not d["may_be_remote"] for d in staged
    )
    assert api.post(base + "/sync").json()["saved"] == 2
    assert set(sent[1:]) == {d["id"] for d in staged}


def test_disabling_after_preparation_skips_delivery(api, monkeypatch):
    ids = records(api)
    cid = ids["client_id"]
    base = f"/api/v1/clients/{cid}/memory"
    f = api.post(
        "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": "Use email."}
    ).json()
    rid = uuid4()
    with session(LOCAL_SUBJECT) as (db, _):
        row = db.execute("select * from feedback where id=%s", (f["id"],)).fetchone()
        service.stage(db, row, "resolution", rid, "Verified email fix.", {})
    monkeypatch.setattr(cfg, "memory_provider", "hindsight")
    original = service.pending

    def disable_before_delivery(db, actor, cid, status, run_id, resolution_id, manual, ids=None):
        if ids:
            api.patch(base + "/settings", json={"enabled": False}).raise_for_status()
        return original(db, actor, cid, status, run_id, resolution_id, manual, ids)

    monkeypatch.setattr(service, "pending", disable_before_delivery)
    monkeypatch.setattr(
        Hindsight, "retain", lambda *_: pytest.fail("Inactive policy sent a document")
    )
    result = service.sync(LOCAL_SUBJECT, cid, resolution_id=rid)
    assert result == {"provider": "hindsight", "saved": 0, "failed": 0}
    assert api.get(base).json()["documents"][0]["status"] == "pending"


def test_reflect_needs_every_source(api, db, monkeypatch):
    conn, _ = db
    ids = records(api)
    f = api.post(
        "/api/v1/feedback", json={**ids, "original_content": "Slow checkout", "confirmed": True}
    ).json()
    row = conn.execute("select * from feedback where id=%s", (f["id"],)).fetchone()
    doc = service.stage(conn, row, "feedback", row["id"], "Slow checkout", {})
    monkeypatch.setattr(cfg, "memory_provider", "hindsight")
    monkeypatch.setattr(cfg, "hindsight_api_key", "unit")
    conn.execute("update memories set status='retained' where id=%s", (doc["id"],))
    known = {"document_id": str(doc["id"])}
    for extra in ({}, {"document_id": "invalid"}, None, known):
        monkeypatch.setattr(
            Hindsight, "query", lambda *args, extra=extra: ([known, extra], "Summary")
        )
        docs, answer = service.recall(
            conn, ids["client_id"], ids["project_id"], "checkout", reflect=True
        )
        assert [d["id"] for d in docs] == [doc["id"]]
        assert answer == ("Summary" if extra == known else None)


def test_disabled_policy_stops_shared_lookup(api, monkeypatch):
    ids = records(api)
    base = "/api/v1/clients/" + ids["client_id"] + "/memory"
    api.patch(base + "/settings", json={"enabled": False}).raise_for_status()
    monkeypatch.setattr(service, "shared", lambda *args: pytest.fail("No lookup while disabled"))
    r = api.post(
        base + "/recall", json={"project_id": ids["project_id"], "query": "orders", "shared": True}
    )
    assert r.status_code == 409


def test_hindsight_requests_source_backed_reflections(monkeypatch):
    monkeypatch.setattr(cfg, "hindsight_api_key", "unit")
    provider = Hindsight("test")
    sources = {"memories": [{"document_id": "source"}]}

    def reflect(path, payload):
        assert path == "/reflect"
        assert payload["fact_types"] == ["world", "experience"]
        assert payload["exclude_mental_models"]
        assert payload["include"] == {"facts": {}}
        assert payload["tags"] == ["project:test"] and payload["tags_match"] == "all_strict"
        return {"based_on": sources, "text": "Advisory summary"}

    monkeypatch.setattr(provider, "call", reflect)
    assert provider.query("test", "tickets", True) == (sources["memories"], "Advisory summary")
    for field in ("directives", "mental_models"):
        sources[field] = [{"id": "untracked"}]
        assert provider.query("test", "tickets", True) == (sources["memories"], None)
        del sources[field]
