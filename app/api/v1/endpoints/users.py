from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.core.db import get_db
from app.repositories.user_repo import UserRepository
from app.services.user_service import UserService
from app.schemas.user import UserCreate, UserResponse, User
from app.core.security import get_current_active_user, check_roles

router = APIRouter()

def get_service(db: AsyncSession = Depends(get_db)) -> UserService:
    repo = UserRepository(db)
    return UserService(repo)

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    service: UserService = Depends(get_service),
    # For now, allow open registration or you can restrict to Admin
    # current_user: User = Depends(check_roles(["Admin"])) 
) -> Any:
    """
    Create a new user.
    """
    return await service.create_user(user_in)

@router.get("/me", response_model=UserResponse)
async def read_users_me(
    current_user: User = Depends(get_current_active_user)
) -> Any:
    """
    Get current user.
    """
    return current_user
