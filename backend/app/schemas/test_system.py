from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class QuestionCreate(BaseModel):
    job_id: int
    question: str
    options: list[str] = Field(min_length=4)
    correct_answer: str


class JobQuestionRead(BaseModel):
    id: int
    job_id: int
    question: str
    options: list[str]
    correct_answer: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TestResultCreate(BaseModel):
    user_id: int
    job_id: int
    score: float
    status: str


class TestResultRead(BaseModel):
    id: int
    user_id: int
    job_id: int
    score: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TestSubmit(BaseModel):
    job_id: int
    answers: dict[str, str]  # question_id -> selected_answer


class TestResponse(BaseModel):
    score: float
    status: str
    message: str


class QuestionDetail(BaseModel):
    order_index: int = 0
    body: str
    options: list[str] = Field(min_length=2)
    correct_index: int = Field(ge=0)


class TestCreate(BaseModel):
    job_id: int
    title: str = Field(min_length=1, max_length=300)
    instructions: str | None = None
    duration_minutes: int = Field(default=30, ge=1, le=480)
    questions: list[QuestionCreate] = Field(default_factory=list)


class TestRead(BaseModel):
    id: int
    job_id: int
    created_by_id: int | None
    title: str
    instructions: str | None
    duration_minutes: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class QuestionRead(BaseModel):
    id: int
    test_id: int
    order_index: int
    body: str
    options: list[Any]
    correct_index: int

    model_config = {"from_attributes": True}


class TestReadWithQuestions(TestRead):
    questions: list[QuestionRead] = []


class QuestionDetail(BaseModel):
    id: int
    test_id: int
    order_index: int
    body: str
    options: list[Any]
    correct_index: int | None = None


class TestDetailRead(TestRead):
    questions: list[QuestionDetail] = []


class AttemptSubmit(BaseModel):
    answers: dict[str, int] = Field(
        description="Map of question_id (as string) to selected option index"
    )


class AttemptRead(BaseModel):
    id: int
    test_id: int
    candidate_id: int
    started_at: datetime
    submitted_at: datetime | None
    score_percent: float | None

    model_config = {"from_attributes": True}
