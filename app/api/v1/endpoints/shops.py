from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Any

from app.core.db import get_db
from app.core.security import get_current_active_user, check_roles
from app.schemas.user import User
from app.services.shop_service import ShopService
from app.schemas.shop import ShopCreate, ShopUpdate, ShopResponse, ShopItemCreate, ShopItemUpdate, ShopItemResponse, ShopItemRatingCreate, ShopItemRatingResponse

router = APIRouter()

def get_service(db: AsyncSession = Depends(get_db)) -> ShopService:
    return ShopService(db)

# --- Shop Endpoints ---
@router.post("/", response_model=ShopResponse, status_code=status.HTTP_201_CREATED)
async def create_shop(
    shop_in: ShopCreate,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(check_roles(["Admin", "Vendor"]))
):
    """
    Create a new shop.
    Roles: Admin, Vendor
    """
    return await service.create_shop(shop_in, current_user.id)

@router.get("/", response_model=List[ShopResponse])
async def list_shops(
    skip: int = 0,
    limit: int = 100,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    List all shops.
    """
    return await service.get_shops(skip, limit)

@router.get("/{shop_id}", response_model=ShopResponse)
async def get_shop(
    shop_id: int,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get shop details.
    """
    return await service.get_shop(shop_id)

@router.patch("/{shop_id}", response_model=ShopResponse)
async def update_shop(
    shop_id: int,
    shop_update: ShopUpdate,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(check_roles(["Admin", "Vendor"]))
):
    """
    Update shop details.
    Roles: Admin, Vendor (Owner)
    """
    return await service.update_shop(shop_id, shop_update, current_user.id, current_user.roles)

@router.delete("/{shop_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_shop(
    shop_id: int,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(check_roles(["Admin", "Vendor"]))
):
    """
    Delete a shop.
    Roles: Admin, Vendor (Owner)
    """
    await service.delete_shop(shop_id, current_user.id, current_user.roles)
    return None

# --- Item Endpoints ---
@router.post("/{shop_id}/items", response_model=ShopItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    shop_id: int,
    item_in: ShopItemCreate,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(check_roles(["Admin", "Vendor"]))
):
    """
    Add item to shop.
    Roles: Admin, Vendor (Owner)
    """
    return await service.create_item(shop_id, item_in, current_user.id, current_user.roles)

@router.get("/{shop_id}/items", response_model=List[ShopItemResponse])
async def list_items(
    shop_id: int,
    skip: int = 0,
    limit: int = 100,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    List items in a shop.
    """
    return await service.get_items(shop_id, skip, limit)

@router.patch("/{shop_id}/items/{item_id}", response_model=ShopItemResponse)
async def update_item(
    shop_id: int,
    item_id: int,
    item_update: ShopItemUpdate,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(check_roles(["Admin", "Vendor"]))
):
    """
    Update item.
    Roles: Admin, Vendor (Owner)
    """
    return await service.update_item(shop_id, item_id, item_update, current_user.id, current_user.roles)

@router.delete("/{shop_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    shop_id: int,
    item_id: int,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(check_roles(["Admin", "Vendor"]))
):
    """
    Delete item.
    Roles: Admin, Vendor (Owner)
    """
    await service.delete_item(shop_id, item_id, current_user.id, current_user.roles)
    return None

# --- Rating Endpoints ---
@router.post("/{shop_id}/items/{item_id}/rate", response_model=ShopItemRatingResponse)
async def rate_item(
    shop_id: int,
    item_id: int,
    rating_in: ShopItemRatingCreate,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    Rate a shop item (1-5) and optionally review it.
    """
    return await service.rate_item(shop_id, item_id, rating_in, current_user.id)

@router.get("/{shop_id}/items/{item_id}/reviews", response_model=List[ShopItemRatingResponse])
async def get_item_reviews(
    shop_id: int,
    item_id: int,
    skip: int = 0,
    limit: int = 100,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get reviews for a shop item.
    """
    return await service.get_item_reviews(shop_id, item_id, skip, limit)

@router.get("/{shop_id}/items/{item_id}", response_model=ShopItemResponse)
async def get_item(
    shop_id: int,
    item_id: int,
    service: ShopService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    Get item details with average rating.
    """
    return await service.get_item_details(shop_id, item_id)