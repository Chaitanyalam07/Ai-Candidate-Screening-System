from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user_optional, require_recruiter
from app.models.application import Application
from app.models.job import JobPost, JobStatus
from app.models.user import User
from app.schemas.application import ApplicationCreate, ApplicationRead, ApplicationUpdate

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def apply_for_job(
    payload: ApplicationCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user_optional)],
) -> Application:
    if current is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Check if job exists and is published
    job = db.get(JobPost, payload.job_id)
    if job is None or job.status != JobStatus.published:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Check if user already applied
    existing = db.execute(
        select(Application).where(
            Application.user_id == current.id,
            Application.job_id == payload.job_id
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Already applied for this job")
    
    application = Application(
        user_id=current.id,
        job_id=payload.job_id,
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get("/user", response_model=list[ApplicationRead])
def get_user_applications(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user_optional)],
) -> list[Application]:
    if current is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    q = (
        select(Application)
        .where(Application.user_id == current.id)
        .order_by(Application.created_at.desc())
    )
    return list(db.execute(q).scalars().all())


@router.get("/job/{job_id}", response_model=list[ApplicationRead])
def get_job_applications(
    job_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> list[Application]:
    # Check if job exists and user owns it
    job = db.get(JobPost, job_id)
    if job is None or job.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Job not found")
    
    q = (
        select(Application)
        .where(Application.job_id == job_id)
        .order_by(Application.created_at.desc())
    )
    return list(db.execute(q).scalars().all())


@router.patch("/{application_id}", response_model=ApplicationRead)
def update_application_status(
    application_id: int,
    payload: ApplicationUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> Application:
    application = db.get(Application, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    
    # Check if user owns the job
    job = db.get(JobPost, application.job_id)
    if job is None or job.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Job not found")
    
    application.status = payload.status
    db.commit()
    db.refresh(application)
    return application