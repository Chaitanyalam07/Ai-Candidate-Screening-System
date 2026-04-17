from datetime import datetime
from pydantic import BaseModel, Field

from app.models.interview import InterviewStatus, InterviewSessionStatus


class InterviewCreate(BaseModel):
    job_id: int
    candidate_id: int
    scheduled_start: datetime
    duration_minutes: int = Field(default=45, ge=15, le=240)
    meeting_url: str | None = None
    notes: str | None = None


class InterviewUpdate(BaseModel):
    scheduled_start: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=15, le=240)
    status: InterviewStatus | None = None
    meeting_url: str | None = None
    notes: str | None = None


class InterviewRead(BaseModel):
    id: int
    job_id: int
    candidate_id: int
    organizer_id: int | None
    scheduled_start: datetime
    duration_minutes: int
    status: InterviewStatus
    meeting_url: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class InterviewQuestion(BaseModel):
    id: int
    category: str
    question: str


class InterviewStartResponse(BaseModel):
    session_id: int
    job_id: int | None
    job_role: str
    questions: list[InterviewQuestion]


class InterviewAnswerRequest(BaseModel):
    session_id: int
    question_id: int
    answer_text: str | None = None


class InterviewAnswerResponse(BaseModel):
    session_id: int
    question_id: int
    answer_text: str
    transcription: str | None = None
    answer_score: float
    communication_score: float
    feedback: str


class InterviewCompleteRequest(BaseModel):
    session_id: int


class InterviewCompleteResponse(BaseModel):
    session_id: int
    answer_score: float
    communication_score: float
    final_score: float
    status: str
    message: str


class InterviewResultRead(BaseModel):
    id: int
    session_id: int
    user_id: int
    job_id: int
    answers: list[dict]
    answer_score: float
    communication_score: float
    final_score: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
