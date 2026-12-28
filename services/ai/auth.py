"""Fail-closed auth for the optional AI service.

Caregiver/reviewer calls forward the Supabase JWT (HS256, verified against
SUPABASE_JWT_SECRET). Server draft jobs use a separate service token and can
only create pending_review drafts. No secret configured -> protected routes
return 503, never open. Core lessons do not depend on this service.
"""
import base64
import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass

from fastapi import Header, HTTPException


@dataclass(frozen=True)
class Principal:
    subject: str
    roles: tuple[str, ...]
    kind: str  # "user" | "service"


def _b64decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def verify_supabase_jwt(token: str, secret: str, now: int | None = None) -> Principal:
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(401, "invalid token")
    header_b, payload_b, signature_b = parts
    try:
        header = json.loads(_b64decode(header_b))
        payload = json.loads(_b64decode(payload_b))
        signature = _b64decode(signature_b)
    except Exception:
        raise HTTPException(401, "invalid token")
    if header.get("alg") != "HS256":
        raise HTTPException(401, "unsupported token algorithm")
    expected = hmac.new(
        secret.encode(), f"{header_b}.{payload_b}".encode(), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(expected, signature):
        raise HTTPException(401, "invalid token signature")
    now = int(time.time()) if now is None else now
    if int(payload.get("exp", 0)) <= now:
        raise HTTPException(401, "token expired")
    if payload.get("aud") not in ("authenticated", None):
        raise HTTPException(401, "invalid token audience")
    subject = payload.get("sub")
    if not subject:
        raise HTTPException(401, "token has no subject")
    app_meta = payload.get("app_metadata") or {}
    roles = app_meta.get("roles") or ([app_meta["role"]] if app_meta.get("role") else ["caregiver"])
    return Principal(subject=str(subject), roles=tuple(str(r) for r in roles), kind="user")


def require_principal(
    authorization: str | None = Header(default=None),
    x_service_token: str | None = Header(default=None),
) -> Principal:
    service_token = os.getenv("AI_SERVICE_TOKEN", "")
    if x_service_token:
        if not service_token:
            raise HTTPException(503, "service auth not configured")
        if hmac.compare_digest(x_service_token, service_token):
            return Principal(subject="ai-service", roles=("service",), kind="service")
        raise HTTPException(401, "invalid service token")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "authentication required")
    secret = os.getenv("SUPABASE_JWT_SECRET", "")
    if not secret:
        raise HTTPException(503, "auth not configured")
    return verify_supabase_jwt(authorization.split(" ", 1)[1].strip(), secret)


def require_roles(principal: Principal, *roles: str) -> Principal:
    if principal.kind == "service" and "service" in roles:
        return principal
    if not set(principal.roles) & set(roles):
        raise HTTPException(403, "insufficient role")
    return principal
