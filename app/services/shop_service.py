from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.repositories.shop_repo import ShopRepository
from app.schemas.shop import ShopCreate, ShopUpdate, ShopItemCreate, ShopItemUpdate, ShopItemRatingCreate
from app.models.shop import Shop, ShopItem, ShopItemRating

class ShopService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ShopRepository(db)

    # --- Shop Logic ---
    async def create_shop(self, shop_in: ShopCreate, owner_id: int) -> Shop:
        # Check if shop with name exists? Model enforces unique name.
        # Could catch IntegrityError or check first.
        shop = await self.repo.create_shop(shop_in, owner_id)
        await self.db.commit()
        await self.db.refresh(shop)
        return shop

    async def get_shops(self, skip: int = 0, limit: int = 100) -> List[Shop]:
        return await self.repo.get_shops(skip, limit)

    async def get_shop(self, shop_id: int) -> Shop:
        shop = await self.repo.get_shop_by_id(shop_id)
        if not shop:
            raise HTTPException(status_code=404, detail="Shop not found")
        # removed shop.average_rating logic
        return shop

    async def update_shop(self, shop_id: int, shop_update: ShopUpdate, user_id: int, user_roles: List[str]) -> Shop:
        shop = await self.get_shop(shop_id)
        
        # Authorization check: Owner or Admin
        if "Admin" not in user_roles and shop.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized to update this shop")

        updated = await self.repo.update_shop(shop, shop_update)
        await self.db.commit()
        await self.db.refresh(updated)
        return updated

    async def delete_shop(self, shop_id: int, user_id: int, user_roles: List[str]) -> None:
        shop = await self.get_shop(shop_id)
        
        if "Admin" not in user_roles and shop.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized to delete this shop")
        
        await self.repo.delete_shop(shop)
        await self.db.commit()

    # --- Item Logic ---
    async def create_item(self, shop_id: int, item_in: ShopItemCreate, user_id: int, user_roles: List[str]) -> ShopItem:
        shop = await self.get_shop(shop_id)
        
        if "Admin" not in user_roles and shop.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized to add items to this shop")

        item = await self.repo.create_item(item_in, shop_id)
        await self.db.commit()
        await self.db.refresh(item)
        return item

    async def get_items(self, shop_id: int, skip: int = 0, limit: int = 100) -> List[ShopItem]:
        # Verify shop exists?
        await self.get_shop(shop_id)
        return await self.repo.get_items(shop_id, skip, limit)

    async def update_item(self, shop_id: int, item_id: int, item_update: ShopItemUpdate, user_id: int, user_roles: List[str]) -> ShopItem:
        shop = await self.get_shop(shop_id)
        
        if "Admin" not in user_roles and shop.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized to update items in this shop")
        
        item = await self.repo.get_item_by_id(item_id)
        if not item or item.shop_id != shop_id:
            raise HTTPException(status_code=404, detail="Item not found in this shop")

        updated = await self.repo.update_item(item, item_update)
        await self.db.commit()
        await self.db.refresh(updated)
        return updated

    async def delete_item(self, shop_id: int, item_id: int, user_id: int, user_roles: List[str]) -> None:
        shop = await self.get_shop(shop_id)
        
        if "Admin" not in user_roles and shop.owner_id != user_id:
             raise HTTPException(status_code=403, detail="Not authorized to delete items in this shop")
        
        item = await self.repo.get_item_by_id(item_id)
        if not item or item.shop_id != shop_id:
            raise HTTPException(status_code=404, detail="Item not found in this shop")

        await self.repo.delete_item(item)
        await self.db.commit()

    # --- Ratings Logic ---
    async def rate_item(self, shop_id: int, item_id: int, rating_in: ShopItemRatingCreate, user_id: int) -> ShopItemRating:
        # Check item exists and belongs to shop
        item = await self.repo.get_item_by_id(item_id)
        if not item or item.shop_id != shop_id:
             raise HTTPException(status_code=404, detail="Item not found in this shop")
        
        shop = await self.repo.get_shop_by_id(shop_id)
        # Prevent owner from rating their own item?
        if shop.owner_id == user_id:
             raise HTTPException(status_code=400, detail="You cannot rate your own shop items")
        
        rating = await self.repo.add_item_rating(rating_in, item_id, user_id)
        await self.db.commit()
        await self.db.refresh(rating)
        return rating

    async def get_item_reviews(self, shop_id: int, item_id: int, skip: int = 0, limit: int = 100) -> List[ShopItemRating]:
        # Check item exists
        item = await self.repo.get_item_by_id(item_id)
        if not item or item.shop_id != shop_id:
             raise HTTPException(status_code=404, detail="Item not found")
        
        return await self.repo.get_item_ratings(item_id, skip, limit)

    async def get_item_details(self, shop_id: int, item_id: int) -> ShopItem:
        item = await self.repo.get_item_by_id(item_id)
        if not item or item.shop_id != shop_id:
             raise HTTPException(status_code=404, detail="Item not found")
        
        item.average_rating = await self.repo.get_item_average_rating(item_id)
        return item
