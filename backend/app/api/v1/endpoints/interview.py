import json
import os
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user
from app.models.interview import InterviewResult, InterviewSession, InterviewSessionStatus
from app.models.job import JobPost
from app.models.user import User
from app.schemas.interview import (
    InterviewAnswerResponse,
    InterviewAnswerRequest,
    InterviewCompleteRequest,
    InterviewCompleteResponse,
    InterviewQuestion,
    InterviewStartResponse,
)

router = APIRouter(prefix="/interview", tags=["interview"])

try:
    import openai
except ImportError:
    openai = None


QUESTION_TEMPLATES = {
    "hr": [
        "Can you tell me about a time you had to work closely with someone whose personality was very different from yours?",
        "What motivates you in your career, and how does this role align with your goals?",
        "How do you handle constructive feedback from a manager or peer?",
    ],
    "technical": [
        "Describe a technical challenge you faced on a project and how you resolved it.",
        "What tools or frameworks do you prefer for building scalable applications, and why?",
        "How do you approach debugging a difficult production issue?",
    ],
    "resume": [
        "Tell me about the most impactful project on your resume and your role in it.",
        "Which accomplishment on your resume are you most proud of and why?",
        "How did your previous experience prepare you for this job role?",
    ],
}


def _ensure_interview_dir() -> Path:
    settings = get_settings()
    path = Path(settings.upload_dir) / "interviews"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _save_upload_file(file: UploadFile, folder: Path) -> str:
    filename = f"{Path(file.filename).stem}_{os.urandom(4).hex()}{Path(file.filename).suffix}"
    destination = folder / filename
    with open(destination, "wb") as buffer:
        buffer.write(file.file.read())
    return str(destination)


def _generate_interview_questions(job_role: str, resume_summary: str | None = None) -> list[InterviewQuestion]:
    questions: list[InterviewQuestion] = []
    categories = ["hr", "technical", "resume"]
    question_id = 1

    for category in categories:
        for prompt in QUESTION_TEMPLATES[category]:
            question_text = prompt
            if category == "technical":
                question_text = f"For a {job_role}, {prompt.lower()}"
            elif category == "resume" and resume_summary:
                question_text = f"Based on your resume, {prompt.lower()} Your resume mentions: {resume_summary}."
            questions.append(
                InterviewQuestion(id=question_id, category=category, question=question_text)
            )
            question_id += 1

    return questions


def _load_whisper_model():
    try:
        import whisper
    except ImportError as exc:
        raise RuntimeError("Whisper is not installed. Install openai-whisper to use audio transcription.") from exc
    return whisper.load_model("small")


def _transcribe_audio(audio_path: str) -> str:
    model = _load_whisper_model()
    result = model.transcribe(audio_path)
    return result["text"].strip()


def _evaluate_with_openai(question: str, answer: str) -> dict:
    settings = get_settings()
    if openai is None or not settings.openai_api_key:
        raise RuntimeError("OpenAI is not configured or package is missing.")
    openai.api_key = settings.openai_api_key
    prompt = (
        "You are an interview evaluator. Respond in strict JSON form with keys: answer_score, communication_score, feedback. "
        "Answer score should be 0-10, communication score should be 0-10. "
        "Evaluate correctness, clarity, confidence, fluency, pronunciation, and hesitation. "
        f"Question: {question}\nAnswer: {answer}\n"
        "Return only valid JSON."
    )
    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=250,
    )
    raw = response.choices[0].message.content.strip()
    return json.loads(raw)


def _fallback_evaluation(question: str, answer: str) -> dict:
    score = min(10.0, max(0.0, len(answer) / 25.0))
    communication = min(10.0, max(0.0, len(answer) / 30.0))
    feedback = (
        "Your answer was clear and well structured." if len(answer.split()) > 10 else "Your answer was brief; add more detail next time."
    )
    return {
        "answer_score": round(score, 1),
        "communication_score": round(communication, 1),
        "feedback": feedback,
    }


def _evaluate_answer(question: str, answer: str) -> dict:
    try:
        return _evaluate_with_openai(question, answer)
    except Exception:
        return _fallback_evaluation(question, answer)


@router.get("/start", response_model=InterviewStartResponse)
def start_interview(
    job_id: int | None = None,
    job_role: str | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> InterviewStartResponse:
    if job_id is None and not job_role:
        raise HTTPException(status_code=400, detail="job_id or job_role is required")

    if job_id is None:
        raise HTTPException(status_code=400, detail="job_id is required")

    job = db.get(JobPost, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job_role = job_role or job.title

    questions = _generate_interview_questions(job_role)

    session = InterviewSession(
        job_id=job.id,
        candidate_id=current.id,
        status=InterviewSessionStatus.active,
        questions=[q.model_dump() for q in questions],
        answers=[],
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return InterviewStartResponse(
        session_id=session.id,
        job_id=job_id,
        job_role=job_role,
        questions=questions,
    )


@router.post("/answer", response_model=InterviewAnswerResponse)
async def submit_interview_answer(
    session_id: Annotated[int, Form(...)],
    question_id: Annotated[int, Form(...)],
    answer_text: Annotated[str | None, Form()] = None,
    audio: Annotated[UploadFile | None, File()] = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> InterviewAnswerResponse:
    session = db.get(InterviewSession, session_id)
    if not session or session.candidate_id != current.id:
        raise HTTPException(status_code=404, detail="Interview session not found")
    if session.status != InterviewSessionStatus.active:
        raise HTTPException(status_code=400, detail="Interview session is not active")

    transcription = None
    if audio is not None:
        audio_folder = _ensure_interview_dir()
        audio_path = _save_upload_file(audio, audio_folder)
        transcription = _transcribe_audio(audio_path)
        answer_text = transcription if not answer_text else answer_text

    if not answer_text:
        raise HTTPException(status_code=400, detail="Answer text or audio is required")

    question_data = next((q for q in session.questions if q.get("id") == question_id), None)
    if question_data is None:
        raise HTTPException(status_code=404, detail="Question not found")

    evaluation = _evaluate_answer(question_data["question"], answer_text)
    answer_record = {
        "question_id": question_id,
        "question": question_data["question"],
        "answer_text": answer_text,
        "transcription": transcription,
        "answer_score": evaluation["answer_score"],
        "communication_score": evaluation["communication_score"],
        "feedback": evaluation["feedback"],
    }
    session.answers = (session.answers or []) + [answer_record]
    db.commit()
    db.refresh(session)

    return InterviewAnswerResponse(
        session_id=session.id,
        question_id=question_id,
        answer_text=answer_text,
        transcription=transcription,
        answer_score=evaluation["answer_score"],
        communication_score=evaluation["communication_score"],
        feedback=evaluation["feedback"],
    )


@router.post("/complete", response_model=InterviewCompleteResponse)
def complete_interview(
    payload: InterviewCompleteRequest,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> InterviewCompleteResponse:
    session = db.get(InterviewSession, payload.session_id)
    if not session or session.candidate_id != current.id:
        raise HTTPException(status_code=404, detail="Interview session not found")
    if not session.answers:
        raise HTTPException(status_code=400, detail="No answers submitted")

    answer_score = sum(item["answer_score"] for item in session.answers)
    communication_score = sum(item["communication_score"] for item in session.answers)
    final_score = answer_score + communication_score
    status_result = "pass" if final_score >= 12 else "fail"

    result = InterviewResult(
        session_id=session.id,
        user_id=current.id,
        job_id=session.job_id,
        answers=session.answers,
        answer_score=round(answer_score, 1),
        communication_score=round(communication_score, 1),
        final_score=round(final_score, 1),
        status=status_result,
    )
    session.status = InterviewSessionStatus.completed
    session.completed_at = datetime.utcnow()
    session.answer_score = result.answer_score
    session.communication_score = result.communication_score
    session.final_score = result.final_score

    db.add(result)
    db.commit()
    db.refresh(session)

    message = (
        "Interview completed. You passed! Review the feedback and await next steps."
        if status_result == "pass"
        else "Interview completed. We appreciate your time and will share feedback soon."
    )

    return InterviewCompleteResponse(
        session_id=session.id,
        answer_score=result.answer_score,
        communication_score=result.communication_score,
        final_score=result.final_score,
        status=status_result,
        message=message,
    )