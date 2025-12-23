from sqlalchemy import String, Integer, Boolean, ForeignKey, Float, Text, Time, DateTime, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.core.db import Base
from typing import List, Optional
from datetime import datetime, time

class Shop(Base):
    __tablename__ = "shops"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    owner_id: Mapped[int] = mapped_column(Integer, index=True) # Vendor ID
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    items: Mapped[List["ShopItem"]] = relationship(back_populates="shop", cascade="all, delete-orphan")


class ShopItem(Base):
    __tablename__ = "shop_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    shop_id: Mapped[int] = mapped_column(ForeignKey("shops.id"))
    name: Mapped[str] = mapped_column(String(255), index=True)
    price: Mapped[float] = mapped_column(Float)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    shop: Mapped["Shop"] = relationship(back_populates="items")
    ratings: Mapped[List["ShopItemRating"]] = relationship(back_populates="item", cascade="all, delete-orphan")


class ShopItemRating(Base):
    __tablename__ = "shop_item_ratings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("shop_items.id"))
    user_id: Mapped[int] = mapped_column(Integer, index=True) # Linked to User
    rating: Mapped[int] = mapped_column(Integer) # 1 to 5
    review: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    item: Mapped["ShopItem"] = relationship(back_populates="ratings")

    __table_args__ = (
        UniqueConstraint('item_id', 'user_id', name='unique_item_user_rating'),
    )
