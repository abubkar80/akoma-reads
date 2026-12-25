import os

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from speech_sounds import LanguageCode, SpeechTestSoundsResponse, get_speech_test_sounds

app = FastAPI(
    title="Akoma Reads AI service",
    description=(
        "Optional AI and speech-feedback service for Akoma Reads. "
        "Core phonics lessons work offline even when this service is unavailable."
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
    allow_headers=["*"],
)


@app.get("/health")
def health():
    """Simple check used by the app and by CI. Lessons must work even if this service is down."""
    return {"status": "ok"}


@app.get("/speech/test-sounds", response_model=SpeechTestSoundsResponse)
def list_speech_test_sounds(
    language: LanguageCode | None = Query(
        default=None,
        description="Optional language filter: en (English), tw (Twi), or ga (Ga).",
    ),
):
    """Return the initial small set of letter sounds planned for speech-feedback testing."""
    return get_speech_test_sounds(language=language)
