from fastapi import HTTPException, status
from typing import Optional
from passlib.context import CryptContext
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserCreate, UserResponse
from app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    def get_password_hash(self, password: str) -> str:
        return pwd_context.hash(password)

    async def create_user(self, user_in: UserCreate) -> UserResponse:
        existing_user = await self.repo.get_by_username(user_in.username)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already registered"
            )
        
        existing_email = await self.repo.get_by_email(user_in.email)
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )

        hashed_password = self.get_password_hash(user_in.password)
        created_user = await self.repo.create_user(user_in, hashed_password)
        return UserResponse.from_orm(created_user)

    async def get_user_by_username(self, username: str) -> Optional[User]:
        return await self.repo.get_by_username(username)
