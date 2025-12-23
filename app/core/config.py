from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "University Food System"
    API_V1_STR: str = "/api/v1"
    # Placeholder DB URL - in production use env vars
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/university_food"
    SECRET_KEY: str = "CHANGE_THIS_SECRET_KEY"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()
