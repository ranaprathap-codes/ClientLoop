import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from app.core.config import cfg
from app.main import app
from app.repositories.db import session
from app.security.auth import LOCAL_SUBJECT

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@pytest.fixture(scope="session")
def seed():
    if cfg.app_mode != "local" or not os.getenv("MIGRATION_DATABASE_URL"):
        pytest.fail("Use a local test DB")
    with psycopg.connect(os.environ["MIGRATION_DATABASE_URL"]) as db:
        if db.info.host not in ("localhost", "127.0.0.1", "db"):
            pytest.fail("Local DB required")
        db.execute("set local search_path=clientloop,pg_catalog")
        for subject in (LOCAL_SUBJECT, uuid4()):
            org = uuid4()
            if db.execute("select 1 from users where auth_user_id=%s", (subject,)).fetchone():
                continue
            db.execute("insert into organizations(id,name) values (%s,'Demo')", (org,))
            db.execute(
                "insert into users(organization_id,auth_user_id,name,email,role) values(%s,%s,'Demo admin','demo@example.test','admin')",
                (org, subject),
            )
    return subject


@pytest.fixture(scope="session")
def api(seed):
    with TestClient(app) as c:
        r = c.post("/api/v1/login", json={"password": cfg.local_password})
        c.headers["Authorization"] = "Bearer " + r.json()["access_token"]
        yield c


@pytest.fixture(autouse=True)
def providers(monkeypatch):
    monkeypatch.setattr(cfg, "memory_provider", "local")
    monkeypatch.setattr(cfg, "local_github_id", "")
    monkeypatch.setattr(cfg, "github_workspace_signup", False)
    monkeypatch.setattr(cfg, "groq_api_key", "")
    monkeypatch.setattr(cfg, "github_use_cli", False)
    monkeypatch.setattr(cfg, "github_token", "")


@pytest.fixture
def db(api):
    with session(LOCAL_SUBJECT) as (conn, actor):
        yield conn, actor
