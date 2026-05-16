from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import oauth2_scheme
from app.auth.jwt import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
)
from app.core.redis import blacklist_token
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models import User
from app.schemas import (
    RefreshTokenRequest,
    StandardActionResponse,
    TokenExchangeResponse,
    UserCreate,
    UserLogin,
    UserRegistrationResponse,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    user_create: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    existing_user = await db.scalar(select(User).where(User.email == user_create.email))
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    user = User(
        email=str(user_create.email),
        hashed_password=hash_password(user_create.password),
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


@router.post("/login", response_model=TokenExchangeResponse)
async def login(
    user_login: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(select(User).where(User.email == user_login.email))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    if not verify_password(user_login.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",  # nosec B105
    }


@router.post("/refresh", response_model=TokenExchangeResponse)
async def refresh_token(
    refresh_token_request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    refresh_token_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
    )

    try:
        payload = decode_refresh_token(refresh_token_request.refresh_token)
        subject = payload.get("sub")
        if subject is None:
            raise refresh_token_exception

        user_id = int(subject)
    except (JWTError, ValueError):
        raise refresh_token_exception

    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise refresh_token_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    new_access_token = create_access_token(user.id)
    new_refresh_token = create_refresh_token(user.id)

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",  # nosec B105
    }


@router.post("/logout", response_model=StandardActionResponse)
async def logout(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise credentials_exception

    jti = payload.get("jti")
    exp = payload.get("exp")
    if jti is None or exp is None:
        raise credentials_exception

    ttl_seconds = int(exp - datetime.now(timezone.utc).timestamp())
    if ttl_seconds > 0:
        await blacklist_token(jti, ttl_seconds)

    return StandardActionResponse(detail="Logout successful")
