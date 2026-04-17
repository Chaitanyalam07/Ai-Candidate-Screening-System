import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.application import Application
    from app.models.interview import Interview, InterviewSession, InterviewResult
    from app.models.test_system import CandidateTest, Question, TestResult
    from app.models.user import User


class JobStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    closed = "closed"


class JobPost(Base):
    __tablename__ = "job_posts"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    employment_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.draft, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    owner: Mapped["User"] = relationship(back_populates="job_posts", foreign_keys=[owner_id])
    applications: Mapped[list["Application"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    tests: Mapped[list["CandidateTest"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    interviews: Mapped[list["Interview"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    interview_sessions: Mapped[list["InterviewSession"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    questions: Mapped[list["Question"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    test_results: Mapped[list["TestResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")
    interview_results: Mapped[list["InterviewResult"]] = relationship(back_populates="job", cascade="all, delete-orphan")
