import os
import re
import uuid
from pathlib import Path
from typing import Annotated

import PyPDF2
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user
from app.models.job import JobPost
from app.models.resume import Resume
from app.models.user import User
from app.schemas.resume import ResumeExtract, ResumeRead

router = APIRouter(prefix="/resumes", tags=["resumes"])

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt"}
MAX_BYTES = 10 * 1024 * 1024

# Common skills for matching
COMMON_SKILLS = {
    'python', 'java', 'javascript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust', 'swift',
    'react', 'angular', 'vue', 'node.js', 'django', 'flask', 'spring', 'hibernate',
    'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'docker', 'kubernetes',
    'aws', 'azure', 'gcp', 'linux', 'git', 'html', 'css', 'typescript', 'scala',
    'machine learning', 'ai', 'data science', 'tensorflow', 'pytorch', 'pandas',
    'numpy', 'scikit-learn', 'nlp', 'computer vision', 'deep learning'
}

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF file."""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to extract text from PDF: {str(e)}")

def extract_resume_info(text: str) -> ResumeExtract:
    """Extract skills, education, and experience from resume text."""
    text_lower = text.lower()
    
    # Extract skills
    skills = []
    for skill in COMMON_SKILLS:
        if skill in text_lower:
            skills.append(skill.title())
    
    # Extract education (simple pattern matching)
    education_patterns = [
        r'(bachelor|master|phd|doctorate|degree|university|college|school).*?in\s+([^\n,.]+)',
        r'(b\.?s\.?|m\.?s\.?|ph\.?d\.?|bachelor|master).*?([^\n,.]+)',
    ]
    education = ""
    for pattern in education_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        if matches:
            education = " ".join([match[1] if isinstance(match, tuple) else match for match in matches[:3]])
            break
    
    # Extract experience (look for job titles and companies)
    experience_patterns = [
        r'(software engineer|developer|manager|analyst|consultant|architect).*?at\s+([^\n,.]+)',
        r'(worked as|position|role).*?([^\n,.]+)',
    ]
    experience_lines = []
    for pattern in experience_patterns:
        matches = re.findall(pattern, text_lower, re.IGNORECASE)
        for match in matches[:5]:  # Limit to 5 experiences
            if isinstance(match, tuple):
                experience_lines.append(f"{match[0].title()} at {match[1].title()}")
            else:
                experience_lines.append(match.title())
    
    experience = "; ".join(experience_lines) if experience_lines else "Experience information not clearly identified"
    
    return ResumeExtract(
        skills=skills,
        education=education or "Education information not clearly identified",
        experience=experience
    )

def calculate_resume_score(resume_skills: list[str], job_skills: list[str]) -> float:
    """Calculate score based on skills match."""
    if not job_skills:
        return 0.0
    
    resume_skills_lower = {skill.lower() for skill in resume_skills}
    job_skills_lower = {skill.lower() for skill in job_skills}
    
    matched_skills = resume_skills_lower.intersection(job_skills_lower)
    score = (len(matched_skills) / len(job_skills_lower)) * 100
    return round(score, 2)


def recommend_job_role(resume_skills: list[str], db: Session) -> str | None:
    if not resume_skills:
        return None

    resume_lower = {skill.lower() for skill in resume_skills}
    best_match = None
    best_score = 0

    jobs = list(db.execute(select(JobPost)).scalars().all())
    for job in jobs:
        job_skills = {skill.lower() for skill in (job.skills or [])}
        if not job_skills:
            continue
        matched = len(resume_lower.intersection(job_skills))
        if matched > best_score:
            best_score = matched
            best_match = job

    return best_match.title if best_match else None


def _ensure_upload_dir() -> Path:
    settings = get_settings()
    path = Path(settings.upload_dir) / "resumes"
    path.mkdir(parents=True, exist_ok=True)
    return path


@router.post("", response_model=ResumeRead, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
    file: Annotated[UploadFile, File()],
    job_id: int | None = None,
) -> Resume:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 10MB)")

    base = _ensure_upload_dir()
    stored_name = f"{current.id}_{uuid.uuid4().hex}{suffix}"
    storage_path = str(base / stored_name)
    
    with open(storage_path, "wb") as f:
        f.write(data)

    # Extract text and analyze
    extracted_text = ""
    extracted_info = None
    score = None
    recommended_role = None
    
    if suffix == ".pdf":
        extracted_text = extract_text_from_pdf(storage_path)
        extracted_info = extract_resume_info(extracted_text)
        
        # Calculate score if job_id provided
        if job_id:
            job = db.get(JobPost, job_id)
            if job:
                score = calculate_resume_score(extracted_info.skills, job.skills or [])
                recommended_role = job.title
            else:
                raise HTTPException(status_code=404, detail="Job not found")

        if not recommended_role and extracted_info.skills:
            recommended_role = recommend_job_role(extracted_info.skills, db)

    resume = Resume(
        owner_id=current.id,
        original_filename=file.filename,
        content_type=file.content_type,
        file_size=len(data),
        storage_path=storage_path,
        extracted_text=extracted_text,
        skills=extracted_info.skills if extracted_info else None,
        education=extracted_info.education if extracted_info else None,
        experience=extracted_info.experience if extracted_info else None,
        score=score,
    )
    if recommended_role:
        resume.recommended_role = recommended_role
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("", response_model=list[ResumeRead])
def list_my_resumes(
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> list[Resume]:
    resumes = list(db.execute(select(Resume).where(Resume.owner_id == current.id)).scalars().all())
    for resume in resumes:
        if resume.skills:
            resume.recommended_role = recommend_job_role(resume.skills, db)
    return resumes


@router.get("/{resume_id}", response_model=ResumeRead)
def get_resume(
    resume_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> Resume:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Resume not found")
    if resume.skills:
        resume.recommended_role = recommend_job_role(resume.skills, db)
    return resume


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> None:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.owner_id != current.id:
        raise HTTPException(status_code=404, detail="Resume not found")
    if os.path.isfile(resume.storage_path):
        os.remove(resume.storage_path)
    db.delete(resume)
    db.commit()
