"""
Authentication & per-user identity.

The dashboard isolates data by `user_id`: every query in db.py filters on the
user resolved here, so a signed-in person only ever sees their own rows.

HOW IDENTITY WORKS
------------------
- The frontend logs in and receives a short-lived JWT.
- Every API call sends `Authorization: Bearer <jwt>`.
- `get_current_user` verifies the JWT signature and returns the user_id.

  IMPORTANT: `login()` below is a STUB. It trusts the username with no password
  so the project runs end to end. The data isolation is real, but the *identity*
  is not verified. Before production, replace `login()` with a real identity
  source — GitHub OAuth fits this stack (see README "Swapping in GitHub OAuth").
  Once you do that, set user_id to the verified GitHub login / id and nothing
  else in the app has to change.
"""
import os
import time
import jwt
from fastapi import Depends, HTTPException, Header

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALG = "HS256"
TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", str(60 * 60 * 12)))  # 12h


def _require_secret():
    if not JWT_SECRET:
        raise HTTPException(
            status_code=500,
            detail="JWT_SECRET is not set on the server. Add it to backend/.env.",
        )


def issue_token(user_id: str) -> str:
    _require_secret()
    now = int(time.time())
    payload = {"sub": user_id, "iat": now, "exp": now + TOKEN_TTL_SECONDS}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def login(username: str) -> str:
    """STUB login — replace with real auth (e.g. GitHub OAuth). See module docstring."""
    user_id = (username or "").strip().lower()
    if not user_id:
        raise HTTPException(status_code=400, detail="username required")
    return issue_token(user_id)


def get_current_user(authorization: str | None = Header(default=None)) -> str:
    """FastAPI dependency: returns the verified user_id or raises 401."""
    _require_secret()
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    return user_id


# Convenience alias for route signatures
CurrentUser = Depends(get_current_user)
