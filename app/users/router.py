from fastapi import APIRouter, Depends

from app.auth.deps import get_current_user
from app.models import User
from app.schemas.user import UserRegistrationResponse


router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRegistrationResponse)
async def read_current_user(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user
