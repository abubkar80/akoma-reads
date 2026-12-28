import base64
import hashlib
import hmac
import json
import os
import time

import pytest
from fastapi.testclient import TestClient

os.environ["SUPABASE_JWT_SECRET"] = "test-secret"
os.environ["AI_SERVICE_TOKEN"] = "svc-test"
from main import app  # noqa: E402

client = TestClient(app)


def token(roles, exp=None, secret="test-secret"):
    def b64(obj):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    head, payload = b64({"alg": "HS256"}), b64({
        "sub": "user-1", "aud": "authenticated",
        "exp": exp or int(time.time()) + 600,
        "app_metadata": {"roles": roles},
    })
    sig = hmac.new(secret.encode(), f"{head}.{payload}".encode(), hashlib.sha256).digest()
    return f"{head}.{payload}.{b64(sig)}"


def test_health_public():
    assert client.get("/health").json() == {"status": "ok"}


def test_protected_requires_auth():
    assert client.get("/speech/test-sounds").status_code == 401


def test_caregiver_sounds_and_practice():
    headers = {"Authorization": f"Bearer {token(['caregiver'])}"}
    assert client.get("/speech/test-sounds", headers=headers).status_code == 200
    res = client.post("/mastery/practice-plan", headers=headers, json={"stats": [
        {"sound": "s", "attempts": 10, "correct": 2, "close": 1},
        {"sound": "m", "attempts": 10, "correct": 9, "close": 1},
        {"sound": "a", "attempts": 0, "correct": 0},
    ]})
    assert res.status_code == 200
    sounds = [i["sound"] for i in res.json()["items"]]
    assert sounds[0] == "a" and "m" not in sounds


def test_expired_and_forged_rejected():
    assert client.get("/speech/test-sounds", headers={
        "Authorization": f"Bearer {token(['caregiver'], exp=1)}"}).status_code == 401
    assert client.get("/speech/test-sounds", headers={
        "Authorization": f"Bearer {token(['admin'], secret='wrong')}"}).status_code == 401


def test_caregiver_cannot_draft_reviewer_and_service_can():
    body = {"day": 1, "language": "en", "sound": "s", "source": "ai_draft",
            "payload": {"words": ["sun"]}, "model_name": "test-model"}
    assert client.post("/content/drafts/validate", json=body, headers={
        "Authorization": f"Bearer {token(['caregiver'])}"}).status_code == 403
    res = client.post("/content/drafts/validate", json=body, headers={
        "Authorization": f"Bearer {token(['reviewer'])}"})
    assert res.status_code == 200 and res.json()["status"] == "pending_review"
    res = client.post("/content/drafts/validate", json=body,
                      headers={"X-Service-Token": "svc-test"})
    assert res.status_code == 200
    assert client.post("/content/drafts/validate", json=body,
                       headers={"X-Service-Token": "nope"}).status_code == 401


def test_ai_draft_needs_provenance():
    body = {"day": 1, "language": "en", "sound": "s", "source": "ai_draft", "payload": {}}
    assert client.post("/content/drafts/validate", json=body,
                       headers={"X-Service-Token": "svc-test"}).status_code == 422
