from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field

from app.memory.service import settings, stage, stage_promise, sync
from app.repositories.db import audit, one, session
from app.schemas.intake import Form, Name
from app.security.auth import admin, identity, work_scope

router = APIRouter()


class Resolution(Form):
    developer_id: UUID
    root_cause: str = Field(min_length=3, max_length=500)
    technical_explanation: str = Field(min_length=3, max_length=1000)
    resolution_description: str = Field(min_length=3, max_length=1000)
    changed_components: list[Name] = Field(min_length=1, max_length=30)
    testing_evidence: str = Field(min_length=3, max_length=1000)
    recurrence_info: str | None = Field(default=None, max_length=400)


class Verification(Form):
    verification_source: str = Field(min_length=3, max_length=500)


@router.post("/tickets/{tid}/resolve")
def resolve(tid: UUID, data: Resolution, state=work_scope):
    db, a = state
    t = one(
        db,
        """select t.* from tickets t join feedback f on f.id=t.feedback_id
    join developer_projects dp on dp.project_id=f.project_id where t.id=%s and dp.developer_id=%s for update of t""",
        tid,
        data.developer_id,
    )
    if t["status"] not in ("open", "closed", "verified", "confirmed"):
        raise HTTPException(409, "Resolve a published ticket first.")
    r = one(
        db,
        """insert into resolutions(organization_id,ticket_id,developer_id,root_cause,technical_explanation,resolution_description,
      changed_components,testing_evidence,recurrence_info,resolved_at)
      values (%s,%s,%s,%s,%s,%s,%s,%s,%s,clock_timestamp()) returning *""",
        a.organization_id,
        tid,
        data.developer_id,
        data.root_cause,
        data.technical_explanation,
        data.resolution_description,
        data.changed_components,
        data.testing_evidence,
        data.recurrence_info,
    )
    db.execute("update tickets set status='resolved' where id=%s", (tid,))
    audit(db, a, "developer resolved", "resolution", r["id"])
    return r


def retain_fix(db, f, r):
    text = " ".join(
        [
            f"Verified fix by {r['developer']} for {r['feature']}.",
            r["title"].rstrip(".") + ".",
            "Cause — " + r["root_cause"].rstrip(".") + ".",
            "Fix — " + r["resolution_description"].rstrip(".") + ".",
            "Verification — " + r["verification_source"].rstrip(".") + ".",
        ]
    )
    return stage(
        db,
        f,
        "resolution",
        r["id"],
        text,
        {
            "feature": r["feature"],
            "developer_id": str(r["developer_id"]),
            "root_cause": r["root_cause"],
        },
        r["verified_at"],
    )


@router.post("/resolutions/{rid}/verify")
def verify(rid: UUID, data: Verification, subject: UUID = Depends(identity)):
    with session(subject) as state:
        db, a = admin(state)
        r, cid = save_verification(db, a, rid, data)
    # Verification and the staged document must commit before contacting Hindsight.
    if cid:
        r["retention"] = sync(subject, cid, resolution_id=rid)
    return r


def save_verification(db, a, rid, data):
    r = one(
        db,
        """update resolutions set verified=true,verified_at=clock_timestamp(),verified_by=%s,verification_source=%s
        where id=%s and not verified returning *""",
        a.id,
        data.verification_source,
        rid,
    )
    info = one(
        db,
        """select f.*,d.name developer,e.feature,t.title from tickets t join developers d on d.id=%s
      join feedback f on f.id=t.feedback_id join extracted_issues e on e.id=t.issue_id where t.id=%s""",
        r["developer_id"],
        r["ticket_id"],
    )
    db.execute("update tickets set status='verified' where id=%s", (r["ticket_id"],))
    db.execute("update feedback set processing_status='resolved' where id=%s", (info["id"],))
    audit(db, a, "verified", "resolution", rid)
    if settings(db, info["client_id"], writing=True)["enabled"]:
        retain_fix(db, info, {**r, **{k: info[k] for k in ("developer", "feature", "title")}})
        return r, info["client_id"]
    return r, None


@router.post("/resolutions/{rid}/confirm")
def confirm(rid: UUID, state=Depends(admin)):
    db, a = state
    ticket = one(
        db,
        """select * from tickets where id=(
        select ticket_id from resolutions where id=%s and verified and not client_confirmed
    ) for update""",
        rid,
    )
    current = one(
        db,
        """select id from resolutions where ticket_id=%s
                       order by resolved_at desc,id desc limit 1""",
        ticket["id"],
    )
    if ticket["status"] != "verified" or current["id"] != rid:
        raise HTTPException(409, "Only the current verified fix can be confirmed.")
    r = one(db, "update resolutions set client_confirmed=true where id=%s returning *", rid)
    db.execute(
        "update tickets set status='confirmed' where id=%s and status='verified'", (r["ticket_id"],)
    )
    audit(db, a, "client confirmed", "resolution", rid)
    return r


class Commitment(Form):
    feedback_id: UUID
    description: str = Field(min_length=3, max_length=1200)
    deadline: date | None = None
    ticket_id: UUID | None = None
    take_ownership: bool = False


class Change(Form):
    status: Literal["pending", "completed", "cancelled"]
    take_ownership: bool = False


@router.get("/promises")
def promises(state=work_scope):
    return (
        state[0]
        .execute("""select p.*,c.name client,pr.name project,case when p.status='pending' and p.deadline<current_date then 'overdue'
      when p.status='pending' and p.deadline is not null then 'upcoming' else p.status end as progress,
      u.name owner from client_promises p join clients c on c.id=p.client_id join projects pr on pr.id=p.project_id
      left join users u on u.id=p.responsible_user_id order by p.deadline nulls last""")
        .fetchall()
    )


@router.post("/promises")
def promise(data: Commitment, state=work_scope):
    db, a = state
    f = one(db, "select * from feedback where id=%s", data.feedback_id)
    if data.ticket_id:
        one(db, "select id from tickets where id=%s and feedback_id=%s", data.ticket_id, f["id"])
    p = one(
        db,
        """insert into client_promises(organization_id,client_id,project_id,description,deadline,source_feedback_id,ticket_id,responsible_user_id,entered_at)
        values (%s,%s,%s,%s,%s,%s,%s,%s,clock_timestamp()) returning *""",
        a.organization_id,
        f["client_id"],
        f["project_id"],
        data.description,
        data.deadline,
        f["id"],
        data.ticket_id,
        a.id if data.take_ownership else None,
    )
    stage_promise(db, f, p, {})
    audit(db, a, "created", "promise", p["id"])
    return p


@router.patch("/promises/{pid}")
def change(pid: UUID, data: Change, state=work_scope):
    db, a = state
    if data.take_ownership:
        if data.status != "pending":
            raise HTTPException(409, "Claim separately from completing the promise.")
        p = db.execute(
            """update client_promises set responsible_user_id=%s
                   where id=%s and status='pending' and responsible_user_id is null returning *""",
            (a.id, pid),
        ).fetchone()
    else:
        p = db.execute(
            """update client_promises set status=%s
                         where id=%s and status='pending' returning *""",
            (data.status, pid),
        ).fetchone()
    if not p:
        raise HTTPException(409, "This promise has changed. Refresh before retrying.")
    audit(db, a, "claimed" if data.take_ownership else data.status, "promise", pid)
    return p
