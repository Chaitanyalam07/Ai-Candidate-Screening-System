import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.application import Application
    from app.models.interview import Interview
    from app.models.job import JobPost
    from app.models.resume import Resume
    from app.models.test_system import CandidateTest, TestAttempt, TestResult


class UserRole(str, enum.Enum):
    candidate = "candidate"
    recruiter = "recruiter"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), default="")
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.candidate, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    resumes: Mapped[list["Resume"]] = relationship(back_populates="owner", cascade="all, delete-orphan")
    job_posts: Mapped[list["JobPost"]] = relationship(back_populates="owner", foreign_keys="JobPost.owner_id")
    applications: Mapped[list["Application"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    tests_created: Mapped[list["CandidateTest"]] = relationship(
        back_populates="created_by_user",
        foreign_keys="[CandidateTest.created_by_id]",
    )
    test_attempts: Mapped[list["TestAttempt"]] = relationship(back_populates="candidate")
    test_results: Mapped[list["TestResult"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    interviews_as_candidate: Mapped[list["Interview"]] = relationship(
        back_populates="candidate",
        foreign_keys="[Interview.candidate_id]",
    )
    interviews_as_organizer: Mapped[list["Interview"]] = relationship(
        back_populates="organizer",
        foreign_keys="[Interview.organizer_id]",
    )
    interview_sessions: Mapped[list["InterviewSession"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    interview_results: Mapped[list["InterviewResult"]] = relationship(back_populates="user", cascade="all, delete-orphan")
