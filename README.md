# AI Hiring System

## Project Synopsis

AI Hiring System is a full-stack hiring platform that combines a FastAPI backend with a Next.js frontend. The project supports candidate and recruiter workflows, including sign-up/login, resume upload and analysis, job posting, test assessments, and interview tracking.

This repository demonstrates how to build a modern hiring application with:
- Role-based authentication for candidates, recruiters, and admins
- Resume upload, extraction, and automated analysis
- Job listings and skill matching
- Candidate assessment tests with scoring
- Interview scheduling and interview session workflows
- A reusable API layer for frontend/backend integration

## Key Features

- **Authentication**: JWT-based login and registration.
- **Resume Upload**: Upload PDF, DOC, DOCX, or TXT resumes.
- **Resume Analysis**: Extract skills, education, experience, and recommend matching job roles.
- **Job Management**: Create and view job postings.
- **Test System**: Generate job-related assessment questions and score candidate responses.
- **Interview Workflow**: Start interview sessions, submit answers, and record final interview results.

## Tech Stack

- Backend: FastAPI, SQLAlchemy, Pydantic, Uvicorn
- Frontend: Next.js 16, React 19, TypeScript, Tailwind CSS
- Database: SQLite by default (configured in `backend/app/config.py`)
- AI / analysis dependencies: OpenAI, Whisper, PyPDF2

## Repository Structure

```
backend/
  requirements.txt
  app/
    api/
      v1/
        endpoints/         # backend API routes
    config.py            # app settings and environment variables
    database.py          # database setup
    main.py              # FastAPI application
    models/              # ORM models
    schemas/             # Pydantic request/response schemas
frontend/
  package.json
  src/
    app/                # Next.js pages and dashboard UI
    components/         # shared UI components
    lib/api.ts          # client API helper functions
```

## Getting Started

### Prerequisites

- Node.js 20+ and npm
- Python 3.12+
- A terminal or shell on Windows

### Backend Setup

1. Open a terminal and change to the backend folder:
   ```bash
   cd "c:\Users\chait\Desktop\Ai hiring system\backend"
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install backend dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the FastAPI backend:
   ```bash
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
5. Confirm the backend is running at:
   - `http://127.0.0.1:8000`
   - `http://127.0.0.1:8000/health`

### Frontend Setup

1. Open a second terminal and change to the frontend folder:
   ```bash
   cd "c:\Users\chait\Desktop\Ai hiring system\frontend"
   ```
2. Install frontend dependencies:
   ```bash
   npm install
   ```
3. Run the Next.js app:
   ```bash
   npm run dev
   ```
4. Open the application in your browser at:
   - `http://localhost:3000`

## Environment Variables

The backend uses `backend/app/config.py` for configuration. The following values can be set in a `.env` file in the backend folder:

```text
DATABASE_URL=sqlite:///./ai_hiring.db
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=60
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
UPLOAD_DIR=uploads
OPENAI_API_KEY=your-openai-api-key
```

If you do not provide a `.env` file, the project uses default settings.

The frontend can also use an environment variable in `frontend/.env.local`:

```text
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

## How the Project Works

- The **frontend** uses `frontend/src/lib/api.ts` to communicate with backend routes.
- The **backend** exposes routes under `/api/v1/`, including resumes, jobs, tests, interviews, and authentication.
- **Resume uploads** are handled by FastAPI, saved to disk, and parsed for text extraction and analysis.
- **Test submissions** are scored on the backend and return pass/fail status.
- **Interview flows** are created from jobs and capture candidate answers.

## Publishing on GitHub

Yes — you can publish this project on GitHub.

1. Create a new GitHub repository.
2. Add this project folder to Git:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<repo-name>.git
   git push -u origin main
   ```
3. Share the repo URL with others.

### Recommended GitHub Notes

- Add `.gitignore` for `.venv`, `node_modules`, and `uploads/`.
- Keep secrets out of Git. Do not commit `.env` or keys.
- Use the root `README.md` for project documentation.

## Deploying on Render

This project should be deployed as two separate Render services:

### 1. Create a PostgreSQL database

In Render, create a PostgreSQL database first. Copy its external connection string and use it as the backend `DATABASE_URL`.

### 2. Deploy the backend

Create a new Render `Web Service` from this GitHub repository with these settings:

- Root Directory: `backend`
- Environment: `Python 3`
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Backend environment variables:

```text
DATABASE_URL=postgresql://...
SECRET_KEY=use-a-long-random-secret
ACCESS_TOKEN_EXPIRE_MINUTES=60
UPLOAD_DIR=uploads
OPENAI_API_KEY=your-openai-api-key
CORS_ORIGINS=https://your-frontend-name.onrender.com
```

Notes:

- Do not use the default SQLite database for production on Render.
- The backend now reads `CORS_ORIGINS` from environment variables, so your Render frontend domain can be allowed without changing code again.

### 3. Deploy the frontend

Create a second Render `Web Service` from the same GitHub repository with these settings:

- Root Directory: `frontend`
- Environment: `Node`
- Build Command: `npm install && npm run build`
- Start Command: `npm start`

Frontend environment variables:

```text
NEXT_PUBLIC_API_URL=https://your-backend-name.onrender.com
```

### 4. Test after deployment

After both services finish deploying:

1. Open the backend URL and test `/health`.
2. Open the frontend URL.
3. Try signup, login, job pages, and resume upload.

## Notes

- The backend CORS allowlist is controlled by `CORS_ORIGINS`.
- Resume analysis currently works best with PDF resumes, though other formats are accepted.
- This prototype is designed for easy extension into a production-ready hiring system.

---

If you want, I can also add a `.gitignore` file and help you push the repository to GitHub step by step.
