from datetime import datetime

from pydantic import BaseModel

from app.models.application import ApplicationStatus


class ApplicationCreate(BaseModel):
    job_id: int


class ApplicationRead(BaseModel):
    id: int
    user_id: int
    job_id: int
    status: ApplicationStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class ApplicationUpdate(BaseModel):
    status: ApplicationStatus