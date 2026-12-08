"""API-key authentication: the key sent in `X-API-Key` is hashed (SHA-256) and compared, in
constant time, with the configured hashes. Plain keys are never stored server-side."""

from __future__ import annotations

import hashlib
import hmac

from fastapi import HTTPException, Request, status

API_KEY_HEADER = "X-API-Key"


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def match_key(key: str | None, hashes: dict[str, str]) -> str | None:
    """Return the key's name if it matches a configured hash, else None."""
    if not key:
        return None
    digest = hash_key(key)
    found = None
    for h, name in hashes.items():
        if hmac.compare_digest(digest, h):
            found = name
    return found


def rate_limit_key(request: Request) -> str:
    """Rate-limit bucket: one per API key (hash), the client address otherwise."""
    key = request.headers.get(API_KEY_HEADER)
    return f"key:{hash_key(key)}" if key else f"ip:{request.client.host if request.client else 'unknown'}"


def require_api_key(request: Request) -> str:
    name = match_key(request.headers.get(API_KEY_HEADER), request.app.state.key_hashes)
    if name is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid API key",
                            headers={"WWW-Authenticate": API_KEY_HEADER})
    return name
