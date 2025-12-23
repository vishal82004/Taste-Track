from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import List, Optional

# --- Shop Item Schemas ---
class ShopItemBase(BaseModel):
    name: str
    price: float
    is_available: bool = True
    category: Optional[str] = None

class ShopItemCreate(ShopItemBase):
    pass

class ShopItemUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    is_available: Optional[bool] = None
    category: Optional[str] = None

class ShopItemResponse(ShopItemBase):
    id: int
    shop_id: int
    created_at: datetime
    average_rating: Optional[float] = None
    
    model_config = ConfigDict(from_attributes=True)

# --- Shop Schemas ---
class ShopBase(BaseModel):
    name: str
    location: Optional[str] = None
    is_open: bool = True
    description: Optional[str] = None

class ShopCreate(ShopBase):
    pass

class ShopUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    is_open: Optional[bool] = None
    description: Optional[str] = None

class ShopResponse(ShopBase):
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime
    items: List[ShopItemResponse] = []
    
    model_config = ConfigDict(from_attributes=True)

# --- Rating Schemas ---
from pydantic import field_validator

class ShopItemRatingBase(BaseModel):
    rating: int
    review: Optional[str] = None
    
    @field_validator('rating')
    def rating_must_be_between_1_and_5(cls, v):
        if not 1 <= v <= 5:
            raise ValueError('Rating must be between 1 and 5')
        return v

class ShopItemRatingCreate(ShopItemRatingBase):
    pass

class ShopItemRatingResponse(ShopItemRatingBase):
    id: int
    user_id: int
    item_id: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)