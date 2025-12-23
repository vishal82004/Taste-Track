from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, and_, func
from typing import List, Optional

from app.models.shop import Shop, ShopItem, ShopItemRating
from app.schemas.shop import ShopCreate, ShopUpdate, ShopItemCreate, ShopItemUpdate, ShopItemRatingCreate

class ShopRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # --- Shop CRUD ---
    async def get_shop_by_id(self, shop_id: int) -> Optional[Shop]:
        # Eager load items? Maybe separate endpoint
        stmt = select(Shop).where(Shop.id == shop_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_shops(self, skip: int = 0, limit: int = 100) -> List[Shop]:
        stmt = select(Shop).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_shop(self, shop_in: ShopCreate, owner_id: int) -> Shop:
        db_shop = Shop(
            name=shop_in.name,
            location=shop_in.location,
            owner_id=owner_id,
            is_open=shop_in.is_open,
            description=shop_in.description
        )
        self.db.add(db_shop)
        return db_shop

    async def update_shop(self, shop: Shop, shop_update: ShopUpdate) -> Shop:
        update_data = shop_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(shop, key, value)
        return shop

    async def delete_shop(self, shop: Shop) -> None:
        await self.db.delete(shop)

    # --- Shop Item CRUD ---
    async def get_item_by_id(self, item_id: int) -> Optional[ShopItem]:
        stmt = select(ShopItem).where(ShopItem.id == item_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_items(self, shop_id: int, skip: int = 0, limit: int = 100) -> List[ShopItem]:
        stmt = select(ShopItem).where(ShopItem.shop_id == shop_id).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_item(self, item_in: ShopItemCreate, shop_id: int) -> ShopItem:
        db_item = ShopItem(
            shop_id=shop_id,
            name=item_in.name,
            price=item_in.price,
            is_available=item_in.is_available,
            category=item_in.category
        )
        self.db.add(db_item)
        return db_item

    async def update_item(self, item: ShopItem, item_update: ShopItemUpdate) -> ShopItem:
        update_data = item_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(item, key, value)
        return item

    async def delete_item(self, item: ShopItem) -> None:
        await self.db.delete(item)

    # --- Item Ratings ---
    async def add_item_rating(self, rating_in: ShopItemRatingCreate, item_id: int, user_id: int) -> ShopItemRating:
        from sqlalchemy.dialects.postgresql import insert as pg_insert
        stmt = pg_insert(ShopItemRating).values(
            item_id=item_id,
            user_id=user_id,
            rating=rating_in.rating,
            review=rating_in.review
        ).on_conflict_do_update(
            index_elements=['item_id', 'user_id'],
            set_={
                "rating": rating_in.rating,
                "review": rating_in.review,
                "created_at": func.now()
            }
        ).returning(ShopItemRating)
        
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def get_item_ratings(self, item_id: int, skip: int = 0, limit: int = 100) -> List[ShopItemRating]:
        stmt = select(ShopItemRating).where(ShopItemRating.item_id == item_id).order_by(ShopItemRating.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_item_average_rating(self, item_id: int) -> Optional[float]:
        stmt = select(func.avg(ShopItemRating.rating)).where(ShopItemRating.item_id == item_id)
        result = await self.db.execute(stmt)
        val = result.scalar()
        return float(val) if val else 0.0