from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, require_recruiter
from app.models.interview import Interview
from app.models.job import JobPost
from app.models.user import User, UserRole
from app.schemas.interview import InterviewCreate, InterviewRead, InterviewUpdate

router = APIRouter(prefix="/interviews", tags=["interviews"])


def _can_manage_job(db: Session, user: User, job_id: int) -> bool:
    job = db.get(JobPost, job_id)
    return job is not None and (job.owner_id == user.id or user.role == UserRole.admin)


@router.post("", response_model=InterviewRead, status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: InterviewCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> Interview:
    if not _can_manage_job(db, current, payload.job_id):
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    interview = Interview(
        job_id=payload.job_id,
        candidate_id=payload.candidate_id,
        organizer_id=current.id,
        scheduled_start=payload.scheduled_start,
        duration_minutes=payload.duration_minutes,
        meeting_url=payload.meeting_url,
        notes=payload.notes,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


@router.get("", response_model=list[InterviewRead])
def list_interviews(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> list[Interview]:
    if current.role == UserRole.admin:
        q = select(Interview).order_by(Interview.scheduled_start.desc())
        return list(db.execute(q).scalars().all())
    if current.role == UserRole.recruiter:
        q = (
            select(Interview)
            .join(JobPost, Interview.job_id == JobPost.id)
            .where(JobPost.owner_id == current.id)
            .order_by(Interview.scheduled_start.desc())
        )
        return list(db.execute(q).scalars().all())
    q = (
        select(Interview)
        .where(Interview.candidate_id == current.id)
        .order_by(Interview.scheduled_start.desc())
    )
    return list(db.execute(q).scalars().all())


@router.get("/{interview_id}", response_model=InterviewRead)
def get_interview(
    interview_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> Interview:
    interview = db.get(Interview, interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    job = db.get(JobPost, interview.job_id)
    assert job is not None
    if interview.candidate_id != current.id and job.owner_id != current.id and current.role != UserRole.admin:
        raise HTTPException(status_code=404, detail="Interview not found")
    return interview


@router.patch("/{interview_id}", response_model=InterviewRead)
def update_interview(
    interview_id: int,
    payload: InterviewUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> Interview:
    interview = db.get(Interview, interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    job = db.get(JobPost, interview.job_id)
    assert job is not None
    allowed = job.owner_id == current.id or current.role == UserRole.admin
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(interview, k, v)
    db.commit()
    db.refresh(interview)
    return interview


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_interview(
    interview_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> None:
    interview = db.get(Interview, interview_id)
    if interview is None:
        raise HTTPException(status_code=404, detail="Interview not found")
    job = db.get(JobPost, interview.job_id)
    assert job is not None
    allowed = job.owner_id == current.id or current.role == UserRole.admin or interview.candidate_id == current.id
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")
    db.delete(interview)
    db.commit()
