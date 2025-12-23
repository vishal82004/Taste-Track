from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Any

from app.core.db import get_db
from app.core.security import get_current_active_user, check_roles
from app.schemas.user import User
from app.services.mess_service import MessService
from app.schemas.mess import (
    MessCreate, MessResponse, MessPublicResponse,
    JoinMessRequest, MessMembershipResponse,
    MessMenuResponse, ReactionCreate, ReactionUpdate, ReactionResponse
)

router = APIRouter()


def get_service(db: AsyncSession = Depends(get_db)) -> MessService:
    return MessService(db)


# ==================== MESS MANAGEMENT (ADMIN) ====================

@router.post("/", response_model=MessResponse, status_code=status.HTTP_201_CREATED)
async def create_mess(
    mess_in: MessCreate,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["admin"]))
) -> Any:
    """
    Create a new mess. Returns the mess with its unique join code.
    Roles: admin
    """
    mess = await service.create_mess(mess_in, current_user.id)
    return mess


@router.get("/my-messes", response_model=List[MessResponse])
async def get_my_messes(
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["admin"]))
) -> Any:
    """
    Get all messes owned by the current admin.
    Roles: admin
    """
    return await service.get_my_messes(current_user.id)


# ==================== MEMBERSHIP (STUDENTS) ====================

@router.post("/join", response_model=MessMembershipResponse)
async def join_mess(
    request: JoinMessRequest,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
) -> Any:
    """
    Join a mess using its unique join code.
    Roles: user (students)
    """
    membership = await service.join_mess(current_user.id, request.join_code)
    return membership


@router.delete("/{mess_id}/leave", status_code=status.HTTP_200_OK)
async def leave_mess(
    mess_id: int,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
) -> Any:
    """
    Leave a mess.
    Roles: user (students)
    """
    await service.leave_mess(current_user.id, mess_id)
    return {"status": "success", "message": "Left the mess successfully"}


@router.get("/my-memberships", response_model=List[MessMembershipResponse])
async def get_my_memberships(
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
) -> Any:
    """
    Get all messes the current user has joined.
    Roles: user (students)
    """
    return await service.get_my_memberships(current_user.id)


# ==================== MENU OPERATIONS ====================

@router.get("/{mess_id}/menu", response_model=List[MessMenuResponse])
async def get_mess_menu(
    mess_id: int,
    skip: int = 0,
    limit: int = 30,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
) -> Any:
    """
    Get menu for a mess. Must be a member to view.
    Roles: user (students)
    """
    return await service.get_menus(current_user.id, mess_id, skip, limit)


@router.post("/{mess_id}/menu/upload", status_code=status.HTTP_200_OK)
async def upload_mess_menu(
    mess_id: int,
    file: UploadFile = File(...),
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["admin"]))
) -> Any:
    """
    Upload a menu file (Excel) for a mess.
    Roles: admin (mess owner only)
    """
    data = await service.upload_menu(file, mess_id, current_user.id)
    return {
        "status": "success", 
        "message": "Menu uploaded and parsed successfully", 
        "data": data
    }


# ==================== REACTIONS ====================

@router.post("/menu/{menu_id}/reaction", response_model=Any)
async def add_reaction(
    menu_id: int,
    reaction: ReactionCreate,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
):
    """
    Add a reaction to a menu item. Must be a member of the mess.
    Roles: user (students)
    """
    result = await service.add_reaction(current_user.id, menu_id, reaction)
    return {
        "status": "success",
        "message": "Reaction added",
        "data": result
    }


@router.patch("/menu/{menu_id}/reaction", response_model=Any)
async def update_reaction(
    menu_id: int,
    reaction_update: ReactionUpdate,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
):
    """
    Modify an existing reaction.
    Roles: user (students)
    """
    result = await service.update_reaction(current_user.id, menu_id, reaction_update)
    return {
        "status": "success",
        "message": "Reaction updated",
        "data": result
    }


@router.delete("/menu/{menu_id}/reaction", response_model=Any)
async def delete_reaction(
    menu_id: int,
    service: MessService = Depends(get_service),
    current_user: User = Depends(check_roles(["user"]))
):
    """
    Soft delete a reaction.
    Roles: user (students)
    """
    await service.delete_reaction(current_user.id, menu_id)
    return {
        "status": "success",
        "message": "Reaction deleted",
        "data": None
    }


@router.get("/menu/{menu_id}/reactions", response_model=Any)
async def get_menu_reactions(
    menu_id: int,
    skip: int = 0,
    limit: int = 100,
    service: MessService = Depends(get_service),
    current_user: User = Depends(get_current_active_user)
):
    """
    List reactions for a menu.
    """
    reactions = await service.get_reactions(menu_id, skip, limit)
    return {
        "status": "success",
        "message": "Reactions retrieved",
        "data": reactions
    }
