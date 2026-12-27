"""
auth.py — JWT authentication for the Email Resume app.

Env vars:
    APP_PASSWORD   — the login password (required for auth to be active)
    JWT_SECRET     — signing key (defaults to hash of APP_PASSWORD)
"""

import os
import hashlib
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

ACCESS_TOKEN_EXPIRE = timedelta(minutes=30)
REFRESH_TOKEN_EXPIRE = timedelta(days=7)

PUBLIC_PATHS = {"/auth/status", "/auth/login", "/auth/refresh", "/docs", "/openapi.json", "/redoc"}


def _get_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if secret:
        return secret
    pw = os.getenv("APP_PASSWORD", "")
    return hashlib.sha256(f"email-resume-{pw}".encode()).hexdigest()


def _get_password() -> str:
    return os.getenv("APP_PASSWORD", "")


def auth_enabled() -> bool:
    return bool(_get_password())


def create_tokens(password: str) -> dict:
    if not auth_enabled():
        raise HTTPException(400, "APP_PASSWORD not configured")
    if password != _get_password():
        raise HTTPException(401, "Invalid password")

    now = datetime.now(timezone.utc)
    secret = _get_secret()
    access = jwt.encode(
        {"sub": "user", "type": "access", "exp": now + ACCESS_TOKEN_EXPIRE},
        secret, algorithm="HS256",
    )
    refresh = jwt.encode(
        {"sub": "user", "type": "refresh", "exp": now + REFRESH_TOKEN_EXPIRE},
        secret, algorithm="HS256",
    )
    return {
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": int(ACCESS_TOKEN_EXPIRE.total_seconds()),
    }


def refresh_access_token(refresh_token: str) -> dict:
    try:
        payload = jwt.decode(refresh_token, _get_secret(), algorithms=["HS256"])
        if payload.get("type") != "refresh":
            raise HTTPException(401, "Invalid token type")
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Refresh token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid refresh token")

    now = datetime.now(timezone.utc)
    access = jwt.encode(
        {"sub": "user", "type": "access", "exp": now + ACCESS_TOKEN_EXPIRE},
        _get_secret(), algorithm="HS256",
    )
    return {
        "access_token": access,
        "expires_in": int(ACCESS_TOKEN_EXPIRE.total_seconds()),
    }


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.method == "OPTIONS":
            return await call_next(request)
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)
        if not auth_enabled():
            return await call_next(request)

        auth_header = request.headers.get("authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(status_code=401, content={"detail": "Missing token"})

        token = auth_header[7:]
        try:
            payload = jwt.decode(token, _get_secret(), algorithms=["HS256"])
            if payload.get("type") != "access":
                return JSONResponse(status_code=401, content={"detail": "Invalid token type"})
        except jwt.ExpiredSignatureError:
            return JSONResponse(status_code=401, content={"detail": "Token expired"})
        except jwt.InvalidTokenError:
            return JSONResponse(status_code=401, content={"detail": "Invalid token"})

        return await call_next(request)
