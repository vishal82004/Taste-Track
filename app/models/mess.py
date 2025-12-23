from sqlalchemy import String, Date, Integer, ForeignKey, Enum, Text, DateTime, Boolean, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.core.db import Base
import enum
import uuid
from datetime import date, datetime
from typing import Optional, List

class ReactionType(str, enum.Enum):
    UP = "up"
    DOWN = "down"


class Mess(Base):
    """Represents a mess/canteen that students can join"""
    __tablename__ = "messes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    join_code: Mapped[str] = mapped_column(String(8), unique=True, index=True, nullable=False)
    owner_id: Mapped[int] = mapped_column(Integer, index=True)  # Admin who created the mess
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    # Relationships
    members: Mapped[List["MessMembership"]] = relationship(back_populates="mess", cascade="all, delete-orphan")
    menus: Mapped[List["MessMenu"]] = relationship(back_populates="mess", cascade="all, delete-orphan")

    @staticmethod
    def generate_join_code() -> str:
        """Generate a unique 8-character join code"""
        return uuid.uuid4().hex[:8].upper()


class MessMembership(Base):
    """Links students to messes they've joined"""
    __tablename__ = "mess_memberships"
    __table_args__ = (
        UniqueConstraint('user_id', 'mess_id', name='unique_user_mess'),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    mess_id: Mapped[int] = mapped_column(ForeignKey("messes.id"), nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    mess: Mapped["Mess"] = relationship(back_populates="members")


class MessMenu(Base):
    __tablename__ = "mess_menus"
    __table_args__ = (
        UniqueConstraint('mess_id', 'date', name='unique_mess_date'),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    mess_id: Mapped[int] = mapped_column(ForeignKey("messes.id"), nullable=False, index=True)
    date: Mapped[date] = mapped_column(Date, index=True)
    breakfast: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lunch: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    dinner: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    # Relationships
    mess: Mapped["Mess"] = relationship(back_populates="menus")
    reactions: Mapped[List["MenuReaction"]] = relationship(back_populates="menu", cascade="all, delete-orphan")


class MenuReaction(Base):
    __tablename__ = "menu_reactions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    menu_id: Mapped[int] = mapped_column(ForeignKey("mess_menus.id"))
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    reaction: Mapped[ReactionType] = mapped_column(Enum(ReactionType))
    comment: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    menu: Mapped["MessMenu"] = relationship(back_populates="reactions")
