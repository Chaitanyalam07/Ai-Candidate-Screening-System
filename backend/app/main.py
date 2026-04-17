from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.api.v1.router import api_router
from app.api.v1.endpoints.auth import router as auth_router
from app.config import get_settings
from app.database import Base, engine
import app.models  # noqa: F401 - register models


def _ensure_resume_table_columns() -> None:
    inspector = inspect(engine)
    if "resumes" not in inspector.get_table_names():
        return

    existing_columns = {col["name"] for col in inspector.get_columns("resumes")}
    with engine.begin() as conn:
        if "extracted_text" not in existing_columns:
            conn.execute(text("ALTER TABLE resumes ADD COLUMN extracted_text TEXT"))
        if "skills" not in existing_columns:
            conn.execute(text("ALTER TABLE resumes ADD COLUMN skills JSON"))
        if "education" not in existing_columns:
            conn.execute(text("ALTER TABLE resumes ADD COLUMN education TEXT"))
        if "experience" not in existing_columns:
            conn.execute(text("ALTER TABLE resumes ADD COLUMN experience TEXT"))
        if "score" not in existing_columns:
            conn.execute(text("ALTER TABLE resumes ADD COLUMN score FLOAT"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    _ensure_resume_table_columns()
    yield


app = FastAPI(title="AI Hiring API", version="0.1.0", lifespan=lifespan)
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

app.include_router(api_router)
app.include_router(auth_router)


@app.get("/")
def root():
    return {
        "status": "ok",
        "message": "AI Hiring API",
        "health": "/health",
        "api": "/api/v1",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
