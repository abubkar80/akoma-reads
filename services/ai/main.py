import os
import time
from collections import defaultdict, deque
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from auth import Principal, require_principal, require_roles
from content_pack import ContentPack, verify_pack
from mastery import PracticePlan, SoundStat, practice_plan
from speech_sounds import LanguageCode, SpeechTestSoundsResponse, get_speech_test_sounds

app = FastAPI(
    title="Akoma Reads AI service",
    description=(
        "Optional AI and speech-feedback service. Core phonics lessons work "
        "offline even when this service is unavailable. AI drafts are never "
        "shown to children without human/native-speaker review."
    ),
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-Service-Token"],
)

_hits: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path != "/health":
        limit = int(os.getenv("AI_RATE_LIMIT_PER_MINUTE", "60"))
        key = request.client.host if request.client else "unknown"
        now = time.time()
        window = _hits[key]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= limit:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
        window.append(now)
    return await call_next(request)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/speech/test-sounds", response_model=SpeechTestSoundsResponse)
def list_speech_test_sounds(
    language: LanguageCode | None = Query(default=None),
    principal: Principal = Depends(require_principal),
):
    require_roles(principal, "caregiver", "reviewer", "admin")
    return get_speech_test_sounds(language=language)


class DraftIn(BaseModel):
    day: int = Field(ge=1, le=90)
    language: LanguageCode
    sound: str = Field(min_length=1, max_length=8)
    source: Literal["ai_draft", "team_sample"]
    payload: dict
    model_name: str | None = None
    prompt_version: str | None = None


class DraftOut(DraftIn):
    status: Literal["pending_review"] = "pending_review"
    created_by: str
    note: str = "Stored as pending_review only. A different reviewer must approve."


@app.post("/content/drafts/validate", response_model=DraftOut)
def validate_draft(draft: DraftIn, principal: Principal = Depends(require_principal)):
    require_roles(principal, "reviewer", "admin", "service")
    if draft.source == "ai_draft" and not draft.model_name:
        raise HTTPException(422, "ai_draft requires model_name provenance")
    return DraftOut(**draft.model_dump(), created_by=principal.subject)


class PracticeIn(BaseModel):
    stats: list[SoundStat] = Field(max_length=64)
    limit: int = Field(default=3, ge=1, le=5)


@app.post("/mastery/practice-plan", response_model=PracticePlan)
def make_practice_plan(body: PracticeIn, principal: Principal = Depends(require_principal)):
    require_roles(principal, "caregiver", "reviewer", "admin")
    return practice_plan(body.stats, body.limit)


@app.post("/content/packs/validate")
def validate_pack(pack: ContentPack, principal: Principal = Depends(require_principal)):
    require_roles(principal, "reviewer", "admin", "service")
    try:
        return verify_pack(pack)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
