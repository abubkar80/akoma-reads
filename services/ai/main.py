from fastapi import FastAPI

app = FastAPI(title="Akoma Reads AI service")


@app.get("/health")
def health():
    """Simple check used by the app and by CI. Lessons must work even if this service is down."""
    return {"status": "ok"}
