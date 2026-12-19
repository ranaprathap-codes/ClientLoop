import secrets
import time
from threading import Lock
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.core.config import cfg
from app.repositories.db import Signup, session

LOCAL_SUBJECT = UUID("10000000-0000-4000-8000-000000000001")
_sessions = {}
_lock = Lock()
bearer = HTTPBearer(auto_error=False)


class Login(BaseModel):
    password: str = Field(min_length=1, max_length=512)


def login(payload: Login):
    if cfg.app_mode != "local":
        raise HTTPException(404)
    if len(cfg.local_password) < 16 or not secrets.compare_digest(
        payload.password.encode(), cfg.local_password.encode()
    ):
        raise HTTPException(401, "Invalid demo password.")
    token = secrets.token_urlsafe(36)
    with _lock:
        for old, exp in list(_sessions.items()):
            if exp <= time.time():
                _sessions.pop(old)
        _sessions[token] = time.time() + 28800
    return {"access_token": token}


def logout(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    if creds:
        with _lock:
            _sessions.pop(creds.credentials, None)
    return {"signed_out": True}


def github_profile(data: dict, subject: UUID) -> Signup | None:
    # Only Supabase's verified identities establish the provider. Names are display-only.
    for account in data.get("identities") or []:
        if account.get("provider") != "github":
            continue
        if account.get("user_id") and account["user_id"] != str(subject):
            continue
        provider_id = str(account.get("provider_id") or account.get("id") or "")
        if not provider_id.isdecimal():
            continue
        if (
            cfg.app_mode == "local"
            and not cfg.github_workspace_signup
            and provider_id != cfg.local_github_id
        ):
            continue
        profile = account.get("identity_data") or {}
        name = str(profile.get("user_name") or profile.get("preferred_username") or "").strip()
        email = data.get("email") if data.get("email_confirmed_at") else None
        return Signup(name[:39] or f"GitHub {provider_id}", email or "")
    return None


def authenticated(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
) -> tuple[UUID, Signup | None]:
    if not creds:
        raise HTTPException(401, "Please sign in.")
    token = creds.credentials
    if cfg.app_mode == "local" and _sessions.get(token, 0) > time.time():
        return LOCAL_SUBJECT, None
    if cfg.app_mode == "supabase" or cfg.signup_enabled:
        try:
            r = httpx.get(
                cfg.supabase_url.rstrip("/") + "/auth/v1/user",
                timeout=8,
                headers={
                    "apikey": cfg.supabase_publishable_key,
                    "Authorization": "Bearer " + token,
                },
            )
            if r.is_success:
                data = r.json()
                if not data.get("is_anonymous"):
                    subject = UUID(data["id"])
                    if subject == LOCAL_SUBJECT:
                        raise HTTPException(403, "The demo requires the local password.")
                    profile = github_profile(data, subject)
                    if cfg.app_mode == "local" and not profile:
                        raise HTTPException(403, "This GitHub account is not enabled locally.")
                    return subject, profile
            if r.status_code >= 500:
                raise HTTPException(503, "Sign-in service unavailable.")
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            raise HTTPException(503, "Could not validate sign-in.")
    raise HTTPException(401, "Sign in again.")


def identity(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> UUID:
    return authenticated(creds)[0]


def workspace(subject: UUID = Depends(identity)):
    with session(subject) as state:
        yield state


# End the transaction before FastAPI sends the response, including admin writes.
work_scope = Depends(workspace, scope="function")


def admin(state=work_scope):
    if state[1].role != "admin":
        raise HTTPException(403, "Workspace admin required.")
    return state
