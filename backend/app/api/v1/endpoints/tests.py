from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user, require_recruiter
from app.models.job import JobPost, JobStatus
from app.models.test_system import CandidateTest, TestAttempt, TestQuestion
from app.models.user import User, UserRole
from app.schemas.test_system import (
    AttemptRead,
    AttemptSubmit,
    QuestionDetail,
    TestCreate,
    TestDetailRead,
    TestRead,
    TestReadWithQuestions,
)

router = APIRouter(prefix="/tests", tags=["tests"])


def _owns_job(db: Session, user: User, job_id: int) -> bool:
    job = db.get(JobPost, job_id)
    return job is not None and (job.owner_id == user.id or user.role == UserRole.admin)


@router.post("", response_model=TestReadWithQuestions, status_code=status.HTTP_201_CREATED)
def create_test(
    payload: TestCreate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(require_recruiter)],
) -> CandidateTest:
    if not _owns_job(db, current, payload.job_id):
        raise HTTPException(status_code=404, detail="Job not found or access denied")
    test = CandidateTest(
        job_id=payload.job_id,
        created_by_id=current.id,
        title=payload.title,
        instructions=payload.instructions,
        duration_minutes=payload.duration_minutes,
        is_active=True,
    )
    db.add(test)
    db.flush()
    for q in payload.questions:
        if q.correct_index >= len(q.options):
            raise HTTPException(status_code=400, detail="correct_index out of range for a question")
        row = TestQuestion(
            test_id=test.id,
            order_index=q.order_index,
            body=q.body,
            options=q.options,
            correct_index=q.correct_index,
        )
        db.add(row)
    db.commit()
    db.refresh(test)
    loaded = db.execute(
        select(CandidateTest)
        .options(selectinload(CandidateTest.questions))
        .where(CandidateTest.id == test.id)
    ).scalar_one()
    return loaded


@router.get("/job/{job_id}", response_model=list[TestRead])
def list_tests_for_job(
    job_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> list[CandidateTest]:
    job = db.get(JobPost, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.published and not _owns_job(db, current, job_id):
        raise HTTPException(status_code=404, detail="Job not found")
    q = select(CandidateTest).where(CandidateTest.job_id == job_id).order_by(CandidateTest.created_at.desc())
    return list(db.execute(q).scalars().all())


@router.get("/{test_id}", response_model=TestDetailRead)
def get_test(
    test_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> TestDetailRead:
    test = db.execute(
        select(CandidateTest).options(selectinload(CandidateTest.questions)).where(CandidateTest.id == test_id)
    ).scalar_one_or_none()
    if test is None:
        raise HTTPException(status_code=404, detail="Test not found")
    job = db.get(JobPost, test.job_id)
    assert job is not None
    owner_view = _owns_job(db, current, job.id)
    candidate_view = current.role == UserRole.candidate and job.status == JobStatus.published and test.is_active
    if not owner_view and not candidate_view:
        raise HTTPException(status_code=403, detail="Not allowed to view this test")
    base = TestRead.model_validate(test)
    questions_out: list[QuestionDetail] = []
    for q in sorted(test.questions, key=lambda x: x.order_index):
        questions_out.append(
            QuestionDetail(
                id=q.id,
                test_id=q.test_id,
                order_index=q.order_index,
                body=q.body,
                options=list(q.options),
                correct_index=q.correct_index if owner_view else None,
            )
        )
    return TestDetailRead(**base.model_dump(), questions=questions_out)


@router.post("/{test_id}/attempts", response_model=AttemptRead, status_code=status.HTTP_201_CREATED)
def start_attempt(
    test_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> TestAttempt:
    if current.role not in (UserRole.candidate, UserRole.admin):
        raise HTTPException(status_code=403, detail="Candidates only")
    test = db.get(CandidateTest, test_id)
    if test is None or not test.is_active:
        raise HTTPException(status_code=404, detail="Test not found")
    job = db.get(JobPost, test.job_id)
    assert job is not None
    if job.status != JobStatus.published:
        raise HTTPException(status_code=404, detail="Test not available")
    existing = db.execute(
        select(TestAttempt).where(
            TestAttempt.test_id == test_id,
            TestAttempt.candidate_id == current.id,
            TestAttempt.submitted_at.is_(None),
        )
    ).scalar_one_or_none()
    if existing:
        return existing
    attempt = TestAttempt(test_id=test_id, candidate_id=current.id)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


@router.post("/{test_id}/attempts/{attempt_id}/submit", response_model=AttemptRead)
def submit_attempt(
    test_id: int,
    attempt_id: int,
    payload: AttemptSubmit,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> TestAttempt:
    attempt = db.get(TestAttempt, attempt_id)
    if attempt is None or attempt.test_id != test_id or attempt.candidate_id != current.id:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.submitted_at is not None:
        raise HTTPException(status_code=400, detail="Already submitted")
    test = db.execute(
        select(CandidateTest).options(selectinload(CandidateTest.questions)).where(CandidateTest.id == test_id)
    ).scalar_one_or_none()
    if test is None:
        raise HTTPException(status_code=404, detail="Test not found")
    questions = {q.id: q for q in test.questions}
    if not questions:
        score = 100.0
    else:
        correct = 0
        for qid, q in questions.items():
            chosen = payload.answers.get(str(qid))
            if chosen is None:
                continue
            if int(chosen) == q.correct_index:
                correct += 1
        score = round(100.0 * correct / len(questions), 2)
    attempt.answers = payload.answers
    attempt.score_percent = score
    attempt.submitted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(attempt)
    return attempt
