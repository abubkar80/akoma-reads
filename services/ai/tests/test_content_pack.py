import os
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

os.environ.setdefault("SUPABASE_JWT_SECRET", "test-secret")
os.environ.setdefault("AI_SERVICE_TOKEN", "svc-test")
from content_pack import ContentPack, payload_hash, verify_pack  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)
FUTURE = datetime.now(timezone.utc) + timedelta(days=30)


def item(day=1, payload=None, status="sample_not_approved", reviewer=None, language="tw"):
    payload = payload or {"word": "ɛkɔm", "sound": "ɛ"}
    return {"day": day, "language": language, "lesson_version": 1,
            "payload": payload, "payload_sha256": payload_hash(payload),
            "native_review_status": status, "reviewer": reviewer}


def pack(**kw):
    body = {"language": "tw", "version": 1, "status": "sample",
            "expires_at": FUTURE.isoformat(), "items": [item()]}
    body.update(kw)
    return body


def test_deterministic_hash_unicode():
    a = ContentPack(**pack()).manifest()
    b = ContentPack(**pack()).manifest()
    assert a == b and len(a["manifest_sha256"]) == 64
    # NFC-equivalent payload hashes identically
    decomposed = {"word": "ɛkɔm", "sound": "ɛ"}
    assert payload_hash(decomposed) == payload_hash({"sound": "ɛ", "word": "ɛkɔm"})


def test_tamper_rejected():
    bad = item()
    bad["payload"] = {"word": "changed"}
    with pytest.raises(ValidationError):
        ContentPack(**pack(items=[bad]))


def test_duplicate_and_language_mismatch_rejected():
    with pytest.raises(ValidationError):
        ContentPack(**pack(items=[item(), item()]))
    with pytest.raises(ValidationError):
        ContentPack(**pack(items=[item(language="ga")]))


def test_sample_cannot_be_pilot_and_approved_needs_reviewer():
    with pytest.raises(ValidationError):
        ContentPack(**pack(status="pilot", expires_at=None))
    with pytest.raises(ValidationError):
        ContentPack(**pack(status="pilot", expires_at=None,
                           items=[item(status="native_approved")]))
    ok = ContentPack(**pack(status="pilot", expires_at=None,
                            items=[item(status="native_approved", reviewer="native-reviewer-1")]))
    assert verify_pack(ok)["status"] == "pilot"


def test_sample_requires_expiry_and_expired_rejected():
    with pytest.raises(ValidationError):
        ContentPack(**pack(expires_at=None))
    expired = ContentPack(**pack(expires_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat()))
    with pytest.raises(ValueError):
        verify_pack(expired)


def test_version_monotonic():
    with pytest.raises(ValueError):
        verify_pack(ContentPack(**pack(version=2)), current_version=2)


def test_validate_endpoint_roles():
    assert client.post("/content/packs/validate", json=pack()).status_code == 401
    res = client.post("/content/packs/validate", json=pack(),
                      headers={"X-Service-Token": "svc-test"})
    assert res.status_code == 200 and res.json()["item_count"] == 1
    bad = pack(status="pilot", expires_at=None)
    assert client.post("/content/packs/validate", json=bad,
                       headers={"X-Service-Token": "svc-test"}).status_code == 422
