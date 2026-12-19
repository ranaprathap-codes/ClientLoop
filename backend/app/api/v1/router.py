from fastapi import APIRouter, Depends, HTTPException

from app.api.v1.endpoints import github, intake, memory, outcomes, runs, settings
from app.core.config import cfg
from app.repositories.db import session
from app.schemas.intake import Form
from app.security.auth import authenticated, work_scope

router = APIRouter()
router.include_router(intake.router)
router.include_router(memory.router)
router.include_router(runs.router)
router.include_router(github.router)
router.include_router(outcomes.router)
router.include_router(settings.router)


@router.get("/workspace")
def workspace_data(state=work_scope):
    """Load the shared lists with one identity check and one scoped connection."""
    db, actor = state
    return {
        "me": actor,
        "settings": settings.settings(state),
        "clients": intake.clients(state),
        "projects": intake.projects(state),
        "developers": intake.developers(state),
        "feedback": intake.feedback(state),
        "tickets": github.ticket_summaries(db),
        "promises": outcomes.promises(state),
        "agent-runs": runs.runs(state),
    }


@router.post("/workspace")
def open_workspace(payload: Form, user=Depends(authenticated)):
    """Open an existing membership or create a private workspace at GitHub sign-in."""
    subject, profile = user
    if not cfg.signup_enabled or not profile:
        raise HTTPException(403, "Workspace signup requires an eligible GitHub account.")
    with session(subject, signup=profile) as state:
        return workspace_data(state)
