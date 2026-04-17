import random
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.job import JobPost
from app.models.test_system import Question, TestResult
from app.models.user import User
from app.schemas.test_system import JobQuestionRead, TestResponse, TestSubmit
from app.services.email_service import send_test_result_email

router = APIRouter(prefix="/test", tags=["test"])

# Sample questions database - in real app, this would be AI-generated
SAMPLE_QUESTIONS = {
    "python": [
        {
            "question": "What is the output of print(2**3)?",
            "options": ["6", "8", "9", "16"],
            "correct_answer": "8"
        },
        {
            "question": "Which of the following is not a Python data type?",
            "options": ["list", "tuple", "dict", "array"],
            "correct_answer": "array"
        },
        {
            "question": "What does 'len()' function do?",
            "options": ["Length of string", "Length of list/tuple", "Both A and B", "None"],
            "correct_answer": "Both A and B"
        },
        {
            "question": "What is a lambda function in Python?",
            "options": ["A named function", "An anonymous function", "A built-in function", "A recursive function"],
            "correct_answer": "An anonymous function"
        },
        {
            "question": "Which keyword is used to handle exceptions in Python?",
            "options": ["try", "catch", "except", "error"],
            "correct_answer": "except"
        }
    ],
    "react": [
        {
            "question": "What is JSX?",
            "options": ["JavaScript XML", "Java Syntax Extension", "JSON XML", "JavaScript Extension"],
            "correct_answer": "JavaScript XML"
        },
        {
            "question": "What hook is used for side effects in React?",
            "options": ["useState", "useEffect", "useContext", "useReducer"],
            "correct_answer": "useEffect"
        },
        {
            "question": "What is the virtual DOM in React?",
            "options": ["A copy of the real DOM", "A JavaScript object", "Both A and B", "None of the above"],
            "correct_answer": "Both A and B"
        },
        {
            "question": "Which method is used to update state in a class component?",
            "options": ["setState", "updateState", "changeState", "modifyState"],
            "correct_answer": "setState"
        }
    ],
    "javascript": [
        {
            "question": "What is the correct way to declare a variable in JavaScript?",
            "options": ["var x = 5;", "variable x = 5;", "v x = 5;", "All of the above"],
            "correct_answer": "var x = 5;"
        },
        {
            "question": "Which operator is used for strict equality in JavaScript?",
            "options": ["==", "===", "!=", "!=="],
            "correct_answer": "==="
        },
        {
            "question": "What does 'this' keyword refer to in JavaScript?",
            "options": ["The current object", "The global object", "Depends on context", "None of the above"],
            "correct_answer": "Depends on context"
        }
    ],
    "sql": [
        {
            "question": "Which SQL command is used to retrieve data from a database?",
            "options": ["INSERT", "UPDATE", "SELECT", "DELETE"],
            "correct_answer": "SELECT"
        },
        {
            "question": "What does SQL stand for?",
            "options": ["Structured Query Language", "Simple Query Language", "Standard Query Language", "System Query Language"],
            "correct_answer": "Structured Query Language"
        },
        {
            "question": "Which clause is used to filter records in SQL?",
            "options": ["WHERE", "FROM", "SELECT", "ORDER BY"],
            "correct_answer": "WHERE"
        }
    ],
    "machine learning": [
        {
            "question": "What is supervised learning?",
            "options": ["Learning with labeled data", "Learning without labels", "Learning from images", "Learning from text"],
            "correct_answer": "Learning with labeled data"
        },
        {
            "question": "Which algorithm is used for classification?",
            "options": ["Linear Regression", "Decision Tree", "K-Means", "PCA"],
            "correct_answer": "Decision Tree"
        }
    ]
}


def generate_questions_for_job(job_skills: list[str]) -> list[dict]:
    """Generate 10 questions based on job skills."""
    questions = []
    
    # Get relevant skills
    available_skills = [skill.lower() for skill in job_skills if skill.lower() in SAMPLE_QUESTIONS]
    
    if not available_skills:
        # Default to python if no matching skills
        available_skills = ["python"]
    
    # Collect all possible questions
    all_questions = []
    for skill in available_skills:
        all_questions.extend(SAMPLE_QUESTIONS[skill])
    
    # If we have enough questions, sample 10
    if len(all_questions) >= 10:
        selected_questions = random.sample(all_questions, 10)
    else:
        # Duplicate if needed
        selected_questions = all_questions * (10 // len(all_questions) + 1)
        selected_questions = selected_questions[:10]
    
    for i, q in enumerate(selected_questions):
        question = q.copy()
        question["id"] = str(i + 1)
        questions.append(question)
    
    return questions


@router.get("/{job_id}", response_model=list[JobQuestionRead])
def get_test_questions(
    job_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> list[Question]:
    """Get questions for a job test."""
    # Check if job exists
    job = db.get(JobPost, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Get existing questions or generate new ones
    questions = list(db.execute(
        select(Question).where(Question.job_id == job_id)
    ).scalars().all())
    
    if not questions:
        # Generate and store questions
        generated = generate_questions_for_job(job.skills or [])
        for q_data in generated:
            question = Question(
                job_id=job_id,
                question=q_data["question"],
                options=q_data["options"],
                correct_answer=q_data["correct_answer"]
            )
            db.add(question)
        db.commit()
        questions = list(db.execute(
            select(Question).where(Question.job_id == job_id)
        ).scalars().all())
    
    return questions


@router.post("/submit", response_model=TestResponse)
def submit_test(
    data: TestSubmit,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> TestResponse:
    """Submit test answers and calculate score."""
    # Get questions for the job
    questions = list(db.execute(
        select(Question).where(Question.job_id == data.job_id)
    ).scalars().all())
    
    if not questions:
        raise HTTPException(status_code=404, detail="No questions found for this job")
    
    # Calculate score
    correct = 0
    total = len(questions)
    
    for question in questions:
        user_answer = data.answers.get(str(question.id))
        if user_answer == question.correct_answer:
            correct += 1
    
    score = (correct / total) * 100
    status_result = "pass" if score >= 60 else "fail"
    
    # Store result
    result = TestResult(
        user_id=current.id,
        job_id=data.job_id,
        score=score,
        status=status_result
    )
    db.add(result)
    db.commit()
    
    # Send email
    try:
        send_test_result_email(current.email, score, status_result)
    except Exception as e:
        # Log error but don't fail the request
        print(f"Failed to send email: {e}")
    
    message = "Congratulations! You passed the test. We'll contact you for the next steps." if status_result == "pass" else "Thank you for taking the test. We appreciate your interest."
    
    return TestResponse(
        score=score,
        status=status_result,
        message=message
    )