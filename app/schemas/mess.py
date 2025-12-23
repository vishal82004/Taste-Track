from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional, List
from enum import Enum

class ReactionType(str, Enum):
    UP = "up"
    DOWN = "down"


# --- Mess Schemas ---
class MessBase(BaseModel):
    name: str
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MessCreate(MessBase):
    pass


class MessResponse(MessBase):
    id: int
    join_code: str
    owner_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class MessPublicResponse(BaseModel):
    """Public response without join_code (for non-admins)"""
    id: int
    name: str
    description: Optional[str] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# --- Mess Membership Schemas ---
class JoinMessRequest(BaseModel):
    join_code: str


class MessMembershipResponse(BaseModel):
    id: int
    user_id: int
    mess_id: int
    joined_at: datetime
    mess: MessPublicResponse

    model_config = ConfigDict(from_attributes=True)


# --- Mess Menu Schemas ---
class MessMenuBase(BaseModel):
    date: date
    breakfast: Optional[str] = None
    lunch: Optional[str] = None
    dinner: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class MessMenuCreate(MessMenuBase):
    mess_id: int


class MessMenuUpdate(BaseModel):
    breakfast: Optional[str] = None
    lunch: Optional[str] = None
    dinner: Optional[str] = None


class MessMenuResponse(MessMenuBase):
    id: int
    mess_id: int
    created_at: datetime
    updated_at: datetime


# --- Reaction Schemas ---
class ReactionBase(BaseModel):
    reaction: ReactionType
    comment: Optional[str] = None


class ReactionCreate(ReactionBase):
    pass


class ReactionUpdate(BaseModel):
    reaction: Optional[ReactionType] = None
    comment: Optional[str] = None


class ReactionResponse(ReactionBase):
    id: int
    user_id: int
    menu_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
