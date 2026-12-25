# FounderBrief AI

Turn a raw startup or product idea into a structured **Problem Statement, Target User, Week-1 MVP Features, GTM First Step, and Top Risk**.

## Architecture
- **Backend (`backend/`)**: FastAPI + Gemini API (`gemini-3.5-flash-lite`) with Pydantic structured JSON output, `slowapi` rate limiting (`10/min`), optional Sentry monitoring, and a single-page Tailwind CSS web UI.
- **CI/CD (`.github/workflows/`)**:
  - `backend-ci.yml`: Runs `ruff` lint + `pytest` on every push/PR, then triggers Render deployment via `RENDER_DEPLOY_HOOK` secret on `main`.
  - `android-ci.yml`: Runs Gradle unit tests + `assembleDebug` on `main` pushes and uploads `app-debug.apk` as a downloadable GitHub Actions artifact.
- **Android Client (`android/`)**: Native Java Android app (`OkHttp` background networking + `MainActivity`) consuming the live `/api/analyze` endpoint.

## Quick Local Run (Backend)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Add GEMINI_API_KEY
uvicorn app.main:app --reload
```

## Run Tests
```bash
cd backend
ruff check app tests
pytest -v
```
