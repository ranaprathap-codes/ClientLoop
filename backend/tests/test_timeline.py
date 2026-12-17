from datetime import UTC, datetime, timedelta

import pytest
from test_graph import issue
from test_intake import records

from app.agents.recurrence.score import analyze
from app.workflows.graphs import triage


def test_verbatim_categories_and_review(api, monkeypatch):
    ids = records(api)
    text = "Prefer short updates. Orders must load quickly. We agreed on a dashboard index."
    row = api.post(
        "/api/v1/feedback", json={**ids, "original_content": text, "confirmed": True}
    ).json()
    base = "/api/v1/clients/" + ids["client_id"] + "/memory"
    payload = {
        **issue,
        "preferences": ["Prefer short updates", "A fabricated preference"],
        "requirements": ["Orders must load quickly"],
        "decisions": ["We agreed on a dashboard index"],
    }
    monkeypatch.setattr(triage, "extract", lambda _: ([payload], 19))
    job = api.post("/api/v1/feedback/" + row["id"] + "/process", json={}).json()
    assert api.get("/api/v1/agent-runs/" + job["id"]).json()["execution_status"] == "complete"
    docs = api.get(base).json()["documents"]
    assert {d["category"] for d in docs} == {"feedback", "preference", "requirement", "decision"}
    assert all("fabricated" not in d["content"] for d in docs)
    edit = {
        "feedback_id": row["id"],
        "category": "requirement",
        "reviewed": True,
        "content": "Inferred requirement",
    }
    assert api.post(base + "/notes", json=edit).status_code == 422
    assert api.post(
        base + "/notes", json={**edit, "content": "Orders must load quickly."}
    ).is_success
    api.post("/api/v1/feedback/" + row["id"] + "/process", json={}).raise_for_status()
    saved = next(d for d in api.get(base).json()["documents"] if d["category"] == "requirement")
    assert (
        saved["metadata"] == {"reviewed": True} and saved["content"] == "Orders must load quickly."
    )
    assert saved["status"] == "pending"
    other = records(api)
    assert (
        api.post("/api/v1/clients/" + other["client_id"] + "/memory/notes", json=edit).status_code
        == 404
    )


def test_old_report_excludes_later_records(api, monkeypatch):
    ids = records(api)
    monkeypatch.setattr(triage, "extract", lambda _: ([issue], 20))

    def new(text):
        return api.post(
            "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": text}
        ).json()["id"]

    def compare(fid):
        job = api.post(f"/api/v1/feedback/{fid}/process", json={"compare": True}).json()
        return api.get("/api/v1/agent-runs/" + job["id"]).json()["result"]

    old, later = new("My dashboard is slow"), new("The dashboard is still slow")
    assert compare(later)["retention"]["saved"] == 1
    assert compare(old)["evidence"] == []
    assert compare(later)["evidence"][0]["feedback_id"] == old


def test_reopened_and_unrelated_symptoms():
    now = datetime.now(UTC)
    d = {
        "category": "feedback",
        "feedback_id": "old",
        "source_id": "old",
        "content": "dashboard slow",
        "occurred_at": now - timedelta(days=1),
        "metadata": {
            "reopened_at": now - timedelta(minutes=1),
            "status": "open",
            "feature": "dashboard",
        },
    }
    assert analyze(issue, "Slow dashboard", [d], reported_at=now)["kind"] == "reopened"
    for when in (None, now, now + timedelta(hours=1)):
        d["metadata"]["reopened_at"] = when
        assert analyze(issue, "Slow dashboard", [d], reported_at=now)["kind"] == "similar"
    assert (
        analyze({**issue, "summary": "Wrong dashboard color"}, "Wrong color", [d], reported_at=now)[
            "kind"
        ]
        == "new"
    )


@pytest.mark.parametrize("disabled", [False, True])
def test_manual_promise_starts_at_review_and_respects_its_deadline(api, monkeypatch, disabled):
    ids = records(api)
    monkeypatch.setattr(triage, "extract", lambda _: ([issue], 20))

    def report(text):
        return api.post(
            "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": text}
        ).json()["id"]

    def compare(fid):
        job = api.post(f"/api/v1/feedback/{fid}/process", json={"compare": True}).json()
        data = api.get("/api/v1/agent-runs/" + job["id"]).json()["result"]
        return [m["content"] for m in data["evidence"] if m["category"] == "promise"]

    source = report("Dashboard slow")
    before = report("Dashboard orders load slowly")
    base = "/api/v1/clients/" + ids["client_id"] + "/memory"
    if disabled:
        api.patch(base + "/settings", json={"enabled": False}).raise_for_status()
    commitment = api.post(
        "/api/v1/promises",
        json={
            "feedback_id": source,
            "description": "Send the dashboard report",
            "deadline": "2027-01-07",
        },
    ).json()
    if disabled:
        assert api.get(base).json()["documents"] == []
        api.patch(base + "/settings", json={"enabled": True}).raise_for_status()
    api.post(base + "/sync").raise_for_status()
    assert compare(before) == []
    compare(source)
    assert compare(before) == []
    after = report("Dashboard still slow")
    available = compare(after)
    assert len(available) == 1 and "2027-01-07" in available[0]
    api.patch(
        "/api/v1/promises/" + commitment["id"], json={"status": "completed"}
    ).raise_for_status()
    assert compare(after) == []


def test_reopening_is_historical_only_after_sync(api, monkeypatch):
    from app.repositories.db import session
    from app.security.auth import LOCAL_SUBJECT

    ids = records(api)
    monkeypatch.setattr(triage, "extract", lambda _: ([issue], 20))

    def report(text):
        return api.post(
            "/api/v1/feedback", json={**ids, "confirmed": True, "original_content": text}
        ).json()["id"]

    def run(fid, compare=True):
        job = api.post(f"/api/v1/feedback/{fid}/process", json={"compare": compare}).json()
        return api.get("/api/v1/agent-runs/" + job["id"]).json()["result"]

    tid = run(report("Slow dashboard"), False)["ticket_ids"][0]
    before = report("Dashboard still slow")
    with session(LOCAL_SUBJECT) as (db, a):
        db.execute("update tickets set sync_status='open',status='open' where id=%s", (tid,))
        db.execute(
            """insert into ticket_sync(organization_id,ticket_id,state,created_at)
          values (%s,%s,'closed',clock_timestamp()-interval '1 minute'),(%s,%s,'open',clock_timestamp())""",
            (a.organization_id, tid, a.organization_id, tid),
        )
    after = report("Slow dashboard orders again")
    assert run(before)["decisions"][0]["recurrence"]["kind"] != "reopened"
    assert run(after)["decisions"][0]["recurrence"]["kind"] == "reopened"
