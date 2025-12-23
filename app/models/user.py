from sqlalchemy import Column, Integer, String, Boolean, ARRAY
from app.core.db import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    roles = Column(ARRAY(String), default=["user"])  # "user" for students, "admin" for shops/messes
    is_active = Column(Boolean, default=True)
