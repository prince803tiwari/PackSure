import re
from pathlib import Path
from typing import Optional

from fastapi import Header, HTTPException, status

from app.core.config import get_settings

_SAFE_NAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


def sanitize_filename(filename: str, fallback: str = "upload") -> str:
    """Strip directory components and unsafe characters from user-supplied filenames."""
    base = Path(filename or fallback).name
    cleaned = _SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned or fallback


def resolve_safe_path(base_dir: Path, relative_path: str) -> Path:
    """
    Resolve a relative path strictly inside base_dir.
    Raises ValueError on directory traversal attempts.
    """
    resolved_base = base_dir.resolve()
    candidate = (resolved_base / relative_path).resolve()
    try:
        candidate.relative_to(resolved_base)
    except ValueError as exc:
        raise ValueError("Unsafe file path outside allowed storage directory.") from exc
    return candidate


def require_optional_auth(
    authorization: Optional[str] = Header(default=None),
) -> None:
    """
    Placeholder authentication dependency hook.
    - When API_AUTH_TOKEN is empty (default local dev), requests are allowed.
    - When API_AUTH_TOKEN is set in .env, requires `Authorization: Bearer <token>`.
    Replace with JWT / OAuth2 verification when user accounts are added.
    """
    expected = get_settings().api_auth_token.strip()
    if not expected:
        return

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to access this resource.",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if token != expected:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid authentication token.",
        )
