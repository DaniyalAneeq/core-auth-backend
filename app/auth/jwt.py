from datetime import UTC, datetime, timedelta
from uuid import uuid4

from jose import JWTError, jwt

from app.core.config import settings


ACCESS_TOKEN_TYPE = "access"  # nosec B105
REFRESH_TOKEN_TYPE = "refresh"  # nosec B105


def _create_token(
    subject: str | int,
    token_type: str,
    secret_key: str,
    expires_delta: timedelta,
) -> str:
    issued_at = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "type": token_type,
        "iat": issued_at,
        "exp": issued_at + expires_delta,
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, secret_key, algorithm=settings.JWT_ALGORITHM)


def _decode_token(token: str, token_type: str, secret_key: str) -> dict:
    payload = jwt.decode(token, secret_key, algorithms=[settings.JWT_ALGORITHM])
    if payload.get("type") != token_type:
        raise JWTError("Invalid token type")
    return payload


def create_access_token(subject: str | int) -> str:
    """Create a signed JWT access token for a subject."""
    return _create_token(
        subject=subject,
        token_type=ACCESS_TOKEN_TYPE,
        secret_key=settings.ACCESS_TOKEN_SECRET_KEY,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(subject: str | int) -> str:
    """Create a signed JWT refresh token for a subject."""
    return _create_token(
        subject=subject,
        token_type=REFRESH_TOKEN_TYPE,
        secret_key=settings.REFRESH_TOKEN_SECRET_KEY,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def decode_access_token(token: str) -> dict:
    """Decode and validate a signed JWT access token."""
    return _decode_token(
        token=token,
        token_type=ACCESS_TOKEN_TYPE,
        secret_key=settings.ACCESS_TOKEN_SECRET_KEY,
    )


def decode_refresh_token(token: str) -> dict:
    """Decode and validate a signed JWT refresh token."""
    return _decode_token(
        token=token,
        token_type=REFRESH_TOKEN_TYPE,
        secret_key=settings.REFRESH_TOKEN_SECRET_KEY,
    )
