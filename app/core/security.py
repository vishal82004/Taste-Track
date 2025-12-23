from datetime import datetime, timedelta
from typing import List, Annotated, Optional, Union
from fastapi import Security, HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from app.core.config import settings
from app.schemas.user import User as UserSchema, TokenData

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/token")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Security(oauth2_scheme)) -> UserSchema:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        roles: List[str] = payload.get("roles", [])
        user_id: int = payload.get("id")

        if username is None or user_id is None:
            raise credentials_exception
        
        # In a generic implementation we might verify against DB here too,
        # but for performance we often trust the signature + expiration.
        # We reconstruct the User object from the token payload.
        token_data = TokenData(username=username, roles=roles, id=user_id)
    except JWTError:
        raise credentials_exception
    
    # Return UserSchema compatible object
    user = UserSchema(
        username=token_data.username,
        email="placeholder@example.com", # Email is not in token usually
        roles=token_data.roles,
        id=token_data.id,
        is_active=True 
    )
    return user

async def get_current_active_user(
    current_user: Annotated[UserSchema, Security(get_current_user)]
) -> UserSchema:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

class RoleChecker:
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, user: UserSchema = Depends(get_current_active_user)):
        # Check if user has ANY of the allowed roles
        if not any(role in user.roles for role in self.allowed_roles):
             raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted"
            )
        return user

def check_roles(roles: List[str]):
    return RoleChecker(roles)
