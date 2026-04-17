from datetime import datetime

from pydantic import BaseModel, Field

from app.models.job import JobStatus


class JobCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str
    skills: list[str] = []
    location: str | None = None
    employment_type: str | None = None
    status: JobStatus = JobStatus.draft


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, max_length=300)
    description: str | None = None
    skills: list[str] | None = None
    location: str | None = None
    employment_type: str | None = None
    status: JobStatus | None = None


class JobRead(BaseModel):
    id: int
    owner_id: int
    title: str
    description: str
    skills: list[str]
    location: str | None
    employment_type: str | None
    status: JobStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
