from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ResumeRead(BaseModel):
    id: int
    owner_id: int
    original_filename: str
    content_type: Optional[str]
    file_size: Optional[int]
    storage_path: str
    extracted_text: Optional[str]
    skills: Optional[list[str]]
    education: Optional[str]
    experience: Optional[str]
    score: Optional[float]
    recommended_role: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ResumeExtract(BaseModel):
    skills: list[str]
    education: str
    experience: str
