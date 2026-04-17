from fastapi import APIRouter

from app.api.v1.endpoints import applications, interviews, interview, job_tests, jobs, resumes, tests

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(resumes.router)
api_router.include_router(jobs.router)
api_router.include_router(applications.router)
api_router.include_router(tests.router)
api_router.include_router(interviews.router)
api_router.include_router(job_tests.router)
api_router.include_router(interview.router)
