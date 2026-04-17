from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user_optional, require_recruiter
from app.models.job import JobPost, JobStatus
from app.models.user import User, UserRole
from app.schemas.job import JobCreate, JobRead, JobUpdate

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobRead])
def list_published_jobs(db: Annotated[Session, Depends(get_db)]) -> list[JobPost]:
    q = (
        select(JobPost)
        .where(JobPost.status == JobStatus.published)
        .order_by(JobPost.created_at.desc())
    )
    return list(db.execute(q).scalars().all())


@router.get("/mine", response_model=list[JobRead])
def list_my_jobs(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> list[JobPost]:
    q = (
        select(JobPost)
        .where(JobPost.owner_id == current.id)
        .order_by(JobPost.created_at.desc())
    )
    return list(db.execute(q).scalars().all())


@router.post("", response_model=JobRead, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> JobPost:
    job = JobPost(
        owner_id=current.id,
        title=payload.title,
        description=payload.description,
        skills=payload.skills,
        location=payload.location,
        employment_type=payload.employment_type,
        status=payload.status,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/{job_id}", response_model=JobRead)
def get_job(
    job_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User | None, Depends(get_current_user_optional)],
) -> JobPost:
    job = db.get(JobPost, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.published:
        if current is None or (current.id != job.owner_id and current.role != UserRole.admin):
            raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.patch("/{job_id}", response_model=JobRead)
def update_job(
    job_id: int,
    payload: JobUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> JobPost:
    job = db.get(JobPost, job_id)
    if job is None or job.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Job not found")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(job, k, v)
    db.commit()
    db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(
    job_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> None:
    job = db.get(JobPost, job_id)
    if job is None or job.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
