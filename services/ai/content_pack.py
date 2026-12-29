"""Deterministic content-pack manifests for offline Akoma Reads packs.

A pack pins exact lesson payloads by SHA-256 so a device can verify what it
downloaded, roll back to a previous version, and prove a pilot pack contains
only native-reviewed items. Sample packs can never validate as pilot packs.
No child data, no secrets, no Akoma Global content belongs in a manifest.
"""
import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, model_validator


def _canonical(value):
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, dict):
        return {unicodedata.normalize("NFC", str(k)): _canonical(v)
                for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, (list, tuple)):
        return [_canonical(v) for v in value]
    return value


def canonical_json(value) -> bytes:
    return json.dumps(_canonical(value), ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def payload_hash(payload: dict) -> str:
    return hashlib.sha256(canonical_json(payload)).hexdigest()


class PackItem(BaseModel):
    day: int = Field(ge=1, le=90)
    language: Literal["en", "tw", "ga"]
    lesson_version: int = Field(ge=1)
    payload: dict
    payload_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    native_review_status: Literal["sample_not_approved", "native_approved"]
    reviewer: str | None = None
    audio_ref: str | None = None
    audio_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def _check(self):
        if payload_hash(self.payload) != self.payload_sha256:
            raise ValueError("payload_sha256 mismatch (tampered or stale item)")
        if self.native_review_status == "native_approved" and not (self.reviewer or "").strip():
            raise ValueError("native_approved item requires a named reviewer")
        if (self.audio_ref is None) != (self.audio_sha256 is None):
            raise ValueError("audio_ref and audio_sha256 must be set together")
        return self


class ContentPack(BaseModel):
    language: Literal["en", "tw", "ga"]
    version: int = Field(ge=1)
    status: Literal["sample", "pilot", "approved"]
    min_schema_version: int = Field(ge=1, default=2)
    expires_at: datetime | None = None
    items: list[PackItem] = Field(min_length=1, max_length=90)

    @model_validator(mode="after")
    def _check(self):
        seen = set()
        for item in self.items:
            if item.language != self.language:
                raise ValueError("pack item language does not match pack language")
            key = (item.day, item.language)
            if key in seen:
                raise ValueError(f"duplicate pack item day {item.day} {item.language}")
            seen.add(key)
            if self.status in ("pilot", "approved") and item.native_review_status != "native_approved":
                raise ValueError("pilot/approved pack cannot contain sample_not_approved items")
        if self.status == "sample" and self.expires_at is None:
            raise ValueError("sample pack requires expires_at")
        return self

    def manifest(self) -> dict:
        items = sorted(self.items, key=lambda i: i.day)
        body = {
            "language": self.language,
            "version": self.version,
            "status": self.status,
            "min_schema_version": self.min_schema_version,
            "expires_at": self.expires_at.astimezone(timezone.utc).isoformat() if self.expires_at else None,
            "item_count": len(items),
            "items": [{
                "day": i.day, "language": i.language,
                "lesson_version": i.lesson_version,
                "payload_sha256": i.payload_sha256,
                "native_review_status": i.native_review_status,
                "reviewer": i.reviewer,
                "audio_ref": i.audio_ref, "audio_sha256": i.audio_sha256,
            } for i in items],
        }
        body["manifest_sha256"] = hashlib.sha256(canonical_json(body)).hexdigest()
        return body


def verify_pack(pack: ContentPack, *, now: datetime | None = None,
                current_version: int | None = None) -> dict:
    """Validate expiry/monotonicity and return the signed-shape manifest.

    Signing itself is a host key operation and deliberately not done here;
    manifest_sha256 is the value a host signer signs.
    """
    now = now or datetime.now(timezone.utc)
    if pack.expires_at is not None and pack.expires_at <= now:
        raise ValueError("pack expired")
    if current_version is not None and pack.version <= current_version:
        raise ValueError("pack version must increase monotonically (rollback = republish higher)")
    return pack.manifest()
