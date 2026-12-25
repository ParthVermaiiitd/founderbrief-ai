import json
import os
from pathlib import Path
from typing import Literal

import httpx
import sentry_sdk
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

load_dotenv()

SENTRY_DSN = os.getenv("SENTRY_DSN", "").strip()
if SENTRY_DSN:
    sentry_sdk.init(dsn=SENTRY_DSN, traces_sample_rate=0.2)

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
)

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="FounderBrief AI",
    description="Turn raw founder ideas into structured MVP & GTM briefs.",
    version="1.0.0",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "static"


class AnalyzeRequest(BaseModel):
    idea: str = Field(..., min_length=10, max_length=2000, description="Raw startup or product idea")
    stage: Literal["idea", "mvp", "scaling"] = "idea"


class BriefResponse(BaseModel):
    problem_statement: str
    target_user: str
    mvp_features: list[str]
    gtm_first_step: str
    top_risk: str


async def generate_brief_with_gemini(idea: str, stage: str) -> BriefResponse:
    """Call Gemini API and return a validated BriefResponse."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY is not configured on the server.",
        )

    prompt = (
        "You are a pragmatic startup product advisor helping early-stage founders.\n"
        f"Stage: {stage}\n"
        f"Founder Idea: {idea}\n\n"
        "Return a valid JSON object with exactly these keys:\n"
        '- "problem_statement": 1-2 crisp sentences defining the core pain point.\n'
        '- "target_user": Specific early adopter persona.\n'
        '- "mvp_features": Array of 3 concrete MVP features to ship in week 1.\n'
        '- "gtm_first_step": 1 actionable go-to-market experiment to get the first 5 users.\n'
        '- "top_risk": The biggest assumption that could kill this product.'
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.4,
        },
    }

    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.post(
            GEMINI_URL,
            params={"key": api_key},
            json=payload,
        )

    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Upstream LLM error ({resp.status_code}).",
        )

    try:
        data = resp.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_text)
        return BriefResponse(**parsed)
    except (KeyError, IndexError, json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Failed to parse structured response from LLM.",
        ) from exc


@app.get("/")
async def serve_ui():
    """Serve the single-page Tailwind web interface."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health_check():
    """Health check endpoint for Render and CI verification."""
    return JSONResponse(
        {
            "status": "ok",
            "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        }
    )


@app.post("/api/analyze", response_model=BriefResponse)
@limiter.limit("10/minute")
async def analyze_idea(request: Request, body: AnalyzeRequest):
    """Analyze a founder idea and return a structured MVP + GTM brief."""
    return await generate_brief_with_gemini(body.idea, body.stage)
