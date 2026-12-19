"""Workspace signup with real scoped Postgres transactions and simulated Supabase Auth."""

import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
import psycopg
import pytest

from app.core.config import cfg
from app.repositories.db import session
from app.security.auth import LOCAL_SUBJECT

WORKSPACE = "/api/v1/workspace"


@pytest.fixture
def github(monkeypatch):
    identities = {}

    def register(login, subject=None):
        subject = str(subject or uuid4())
        identities[login] = {
            "id": subject,
            "email": f"{login}@example.test",
            "email_confirmed_at": "2026-01-01T00:00:00Z",
            "identities": [
                {
                    "provider": "github",
                    "provider_id": str(100 + len(identities)),
                    "user_id": subject,
                    "identity_data": {"user_name": login},
                }
            ],
        }
        return {"Authorization": "Bearer " + login}, identities[login]

    def verify(url, headers, **kwargs):
        user = identities.get(headers["Authorization"].split()[-1])
        return httpx.Response(200, json=user) if user else httpx.Response(401)

    monkeypatch.setattr(httpx, "get", verify)
    monkeypatch.setattr(cfg, "supabase_url", "https://example.test")
    monkeypatch.setattr(cfg, "supabase_publishable_key", "sb_publishable_test")
    return register


def test_local_oauth_gets_empty_workspace_and_password_keeps_demo(api, github, monkeypatch):
    demo = api.get(WORKSPACE).json()
    headers, user = github("river")
    monkeypatch.setattr(cfg, "local_github_id", "100")
    assert api.get(WORKSPACE, headers=headers).status_code == 403
    response = api.post(WORKSPACE, headers=headers, json={})
    assert response.status_code == 200
    personal = response.json()
    assert personal["me"]["auth_user_id"] == user["id"]
    assert personal["me"]["role"] == "admin"
    assert personal["settings"]["id"] != demo["settings"]["id"]
    assert personal["settings"]["name"] == "river's workspace"
    for key in (
        "clients",
        "projects",
        "feedback",
        "tickets",
        "developers",
        "promises",
        "agent-runs",
    ):
        assert personal[key] == []
    client = api.post(
        "/api/v1/clients", headers=headers, json={"name": "Private", "industry": "Retail"}
    ).json()
    assert api.get("/api/v1/clients/" + client["id"]).status_code == 404
    assert api.get(WORKSPACE).json()["me"] == demo["me"]
    assert api.get("/api/v1/integrations/github/status", headers=headers).json() == {
        "connection": None,
        "allowed": None,
    }
    assert api.post(WORKSPACE, headers=headers, json={}).json()["clients"][0]["id"] == client["id"]


def test_two_github_users_are_isolated_and_signup_is_atomic(api, github, monkeypatch):
    monkeypatch.setattr(cfg, "app_mode", "supabase")
    first, user = github("first")
    second, _ = github("second")
    assert api.post(WORKSPACE, headers=first, json={}).status_code == 403
    monkeypatch.setattr(cfg, "github_workspace_signup", True)
    assert api.get("/api/v1/config").json()["github_signup"]

    def open_first(_):
        return api.post(WORKSPACE, headers=first, json={}).json()["me"]["organization_id"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = set(pool.map(open_first, range(4)))
    assert len(ids) == 1
    with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"]) as db:
        assert db.execute(
            "select count(*) from clientloop.organizations where personal_owner=%s", (user["id"],)
        ).fetchone() == (1,)
    client = api.post(
        "/api/v1/clients", headers=first, json={"name": "Studio", "industry": "Design"}
    ).json()
    other = api.post(WORKSPACE, headers=second, json={}).json()
    assert other["settings"]["id"] not in ids
    assert other["clients"] == []
    assert api.get("/api/v1/clients/" + client["id"], headers=second).status_code == 404


def test_signup_preserves_existing_team_membership(api, github, monkeypatch):
    monkeypatch.setattr(cfg, "app_mode", "supabase")
    monkeypatch.setattr(cfg, "github_workspace_signup", True)
    headers, user = github("invited")
    with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"]) as db:
        org = db.execute(
            "insert into clientloop.organizations(name) values ('Team') returning id"
        ).fetchone()[0]
        db.execute(
            """insert into clientloop.users(organization_id,auth_user_id,name,email,role)
               values (%s,%s,'Member',%s,'member')""",
            (org, user["id"], user["email"]),
        )
    response = api.post(WORKSPACE, headers=headers, json={})
    assert response.status_code == 200
    result = response.json()
    assert result["settings"]["id"] == str(org)
    assert result["me"]["role"] == "member"


def test_signup_requires_github_and_ignores_untrusted_profile(api, github, monkeypatch):
    monkeypatch.setattr(cfg, "github_workspace_signup", True)
    headers, user = github("pending")
    user["user_metadata"] = {"provider": "github", "role": "admin", "provider_id": "100"}
    account = user.pop("identities")
    assert api.post(WORKSPACE, headers=headers, json={}).status_code == 403
    user["identities"] = account
    user["is_anonymous"] = True
    assert api.post(WORKSPACE, headers=headers, json={}).status_code == 401
    user["is_anonymous"] = False
    assert api.post(WORKSPACE, headers=headers, json={"role": "admin"}).status_code == 422
    assert api.get(WORKSPACE, headers=headers).status_code == 403
    reserved, _ = github("reserved", LOCAL_SUBJECT)
    assert api.get(WORKSPACE, headers=reserved).status_code == 403
    assert api.post(WORKSPACE, json={}).status_code == 403


def test_local_signup_for_different_accounts_keeps_demo_private(api, github, monkeypatch):
    monkeypatch.setattr(cfg, "github_workspace_signup", True)
    demo = api.get(WORKSPACE).json()
    owners = {demo["settings"]["id"]}
    for name in ("river", "forest"):
        headers, _ = github(name)
        response = api.post(WORKSPACE, headers=headers, json={})
        assert response.status_code == 200
        owners.add(response.json()["settings"]["id"])
        assert api.get(WORKSPACE, headers=headers).json()["feedback"] == []
    assert len(owners) == 3
    assert api.get(WORKSPACE).json()["settings"]["id"] == demo["settings"]["id"]


def test_database_blocks_adding_another_subject_or_changing_ownership(api, github, monkeypatch):
    monkeypatch.setattr(cfg, "github_workspace_signup", True)
    headers, user = github("owner")
    assert api.post(WORKSPACE, headers=headers, json={}).status_code == 200
    with session(user["id"]) as (db, actor):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
            db.execute(
                """insert into users(organization_id,auth_user_id,name,email,role)
                   values (%s,%s,'Other','other@example.test','admin')""",
                (actor.organization_id, uuid4()),
            )
        with pytest.raises(psycopg.errors.InsufficientPrivilege), db.transaction():
            db.execute("update organizations set personal_owner=%s", (uuid4(),))
