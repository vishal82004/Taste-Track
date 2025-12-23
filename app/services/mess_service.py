from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from app.repositories.mess_repo import MessRepository
from app.services.menu_parser import MenuParser
from app.schemas.mess import MessCreate, MessMenuCreate, MessMenuBase, ReactionCreate, ReactionUpdate
from app.models.mess import Mess, MessMembership, MessMenu, MenuReaction


class MessService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = MessRepository(db)

    # --- Mess Management (Admin) ---
    async def create_mess(self, mess_in: MessCreate, owner_id: int) -> Mess:
        mess = await self.repo.create_mess(mess_in, owner_id)
        await self.db.commit()
        await self.db.refresh(mess)
        return mess

    async def get_my_messes(self, owner_id: int) -> List[Mess]:
        """Get all messes owned by the admin"""
        return await self.repo.get_messes_by_owner(owner_id)

    async def get_mess_by_id(self, mess_id: int) -> Optional[Mess]:
        return await self.repo.get_mess_by_id(mess_id)

    # --- Membership (Students) ---
    async def join_mess(self, user_id: int, join_code: str) -> MessMembership:
        """Student joins a mess using its unique code"""
        mess = await self.repo.get_mess_by_join_code(join_code)
        if not mess:
            raise HTTPException(status_code=404, detail="Invalid join code")
        
        if not mess.is_active:
            raise HTTPException(status_code=400, detail="This mess is not active")
        
        # Check if already a member
        existing = await self.repo.get_membership(user_id, mess.id)
        if existing:
            raise HTTPException(status_code=400, detail="Already a member of this mess")
        
        membership = await self.repo.join_mess(user_id, mess.id)
        await self.db.commit()
        await self.db.refresh(membership)
        # Load the mess relationship
        membership.mess = mess
        return membership

    async def leave_mess(self, user_id: int, mess_id: int) -> None:
        """Student leaves a mess"""
        membership = await self.repo.get_membership(user_id, mess_id)
        if not membership:
            raise HTTPException(status_code=404, detail="Not a member of this mess")
        
        await self.repo.leave_mess(membership)
        await self.db.commit()

    async def get_my_memberships(self, user_id: int) -> List[MessMembership]:
        """Get all messes the student has joined"""
        return await self.repo.get_user_memberships(user_id)

    async def check_membership(self, user_id: int, mess_id: int) -> bool:
        """Check if user is a member of the mess"""
        return await self.repo.is_member(user_id, mess_id)

    # --- Menu Operations ---
    async def get_menus(self, user_id: int, mess_id: int, skip: int = 0, limit: int = 30) -> List[MessMenu]:
        """Get menus for a mess (must be a member)"""
        if not await self.check_membership(user_id, mess_id):
            raise HTTPException(status_code=403, detail="You must join this mess to view its menu")
        
        return await self.repo.get_menus_for_mess(mess_id, skip, limit)

    async def upload_menu(self, file: UploadFile, mess_id: int, owner_id: int) -> List[MessMenuCreate]:
        """Upload menu for a mess (owner only)"""
        mess = await self.repo.get_mess_by_id(mess_id)
        if not mess:
            raise HTTPException(status_code=404, detail="Mess not found")
        
        if mess.owner_id != owner_id:
            raise HTTPException(status_code=403, detail="You can only upload menus for your own mess")
        
        # Parse the file
        menus_data = await MenuParser.parse_menu_file(file)
        
        saved_menus = []
        for menu_data in menus_data:
            # Add mess_id to each menu
            menu_with_mess = MessMenuCreate(
                mess_id=mess_id,
                date=menu_data.date,
                breakfast=menu_data.breakfast,
                lunch=menu_data.lunch,
                dinner=menu_data.dinner
            )
            saved = await self.repo.upsert_menu(menu_with_mess)
            saved_menus.append(menu_with_mess)
        
        await self.db.commit()
        return saved_menus

    # --- Reactions ---
    async def add_reaction(self, user_id: int, menu_id: int, reaction_in: ReactionCreate) -> MenuReaction:
        menu = await self.repo.get_menu_by_id(menu_id)
        if not menu:
            raise HTTPException(status_code=404, detail="Menu not found")
        
        # Check membership
        if not await self.check_membership(user_id, menu.mess_id):
            raise HTTPException(status_code=403, detail="You must join this mess to react")
        
        reaction = await self.repo.add_reaction(reaction_in, menu_id, user_id)
        await self.db.commit()
        await self.db.refresh(reaction)
        return reaction

    async def update_reaction(self, user_id: int, menu_id: int, update_in: ReactionUpdate) -> MenuReaction:
        reaction = await self.repo.get_reaction(menu_id, user_id)
        if not reaction:
            raise HTTPException(status_code=404, detail="Reaction not found")
            
        updated = await self.repo.update_reaction(reaction, update_in)
        await self.db.commit()
        await self.db.refresh(updated)
        return updated

    async def delete_reaction(self, user_id: int, menu_id: int) -> None:
        reaction = await self.repo.get_reaction(menu_id, user_id)
        if not reaction:
            raise HTTPException(status_code=404, detail="Reaction not found")
        
        await self.repo.delete_reaction(reaction)
        await self.db.commit()

    async def get_reactions(self, menu_id: int, skip: int = 0, limit: int = 100) -> List[MenuReaction]:
        return await self.repo.get_reactions_for_menu(menu_id, skip, limit)
