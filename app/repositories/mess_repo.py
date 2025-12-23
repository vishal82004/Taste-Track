from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, and_, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import date as date_type

from app.models.mess import Mess, MessMembership, MessMenu, MenuReaction
from app.schemas.mess import MessCreate, MessMenuCreate, ReactionCreate, ReactionUpdate


class MessRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # --- Mess CRUD ---
    async def create_mess(self, mess_in: MessCreate, owner_id: int) -> Mess:
        join_code = Mess.generate_join_code()
        # Ensure uniqueness (rare collision)
        while await self.get_mess_by_join_code(join_code):
            join_code = Mess.generate_join_code()
        
        db_mess = Mess(
            name=mess_in.name,
            description=mess_in.description,
            join_code=join_code,
            owner_id=owner_id
        )
        self.db.add(db_mess)
        return db_mess

    async def get_mess_by_id(self, mess_id: int) -> Optional[Mess]:
        stmt = select(Mess).where(Mess.id == mess_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_mess_by_join_code(self, join_code: str) -> Optional[Mess]:
        stmt = select(Mess).where(Mess.join_code == join_code.upper())
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_messes_by_owner(self, owner_id: int) -> List[Mess]:
        stmt = select(Mess).where(Mess.owner_id == owner_id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    # --- Membership ---
    async def join_mess(self, user_id: int, mess_id: int) -> MessMembership:
        membership = MessMembership(user_id=user_id, mess_id=mess_id)
        self.db.add(membership)
        return membership

    async def get_membership(self, user_id: int, mess_id: int) -> Optional[MessMembership]:
        stmt = select(MessMembership).where(
            and_(MessMembership.user_id == user_id, MessMembership.mess_id == mess_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_memberships(self, user_id: int) -> List[MessMembership]:
        stmt = select(MessMembership).where(
            MessMembership.user_id == user_id
        ).options(selectinload(MessMembership.mess))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def leave_mess(self, membership: MessMembership) -> None:
        await self.db.delete(membership)

    async def is_member(self, user_id: int, mess_id: int) -> bool:
        membership = await self.get_membership(user_id, mess_id)
        return membership is not None

    # --- Menu Operations ---
    async def get_menu_by_date(self, mess_id: int, check_date: date_type) -> Optional[MessMenu]:
        stmt = select(MessMenu).where(
            and_(MessMenu.mess_id == mess_id, MessMenu.date == check_date)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_menu_by_id(self, menu_id: int) -> Optional[MessMenu]:
        stmt = select(MessMenu).where(MessMenu.id == menu_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_menus_for_mess(self, mess_id: int, skip: int = 0, limit: int = 30) -> List[MessMenu]:
        stmt = select(MessMenu).where(
            MessMenu.mess_id == mess_id
        ).order_by(MessMenu.date.desc()).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def upsert_menu(self, menu_in: MessMenuCreate) -> MessMenu:
        from sqlalchemy.dialects.postgresql import insert as pg_insert
        
        stmt = pg_insert(MessMenu).values(
            mess_id=menu_in.mess_id,
            date=menu_in.date,
            breakfast=menu_in.breakfast,
            lunch=menu_in.lunch,
            dinner=menu_in.dinner
        ).on_conflict_do_update(
            index_elements=['mess_id', 'date'],
            set_={
                "breakfast": menu_in.breakfast,
                "lunch": menu_in.lunch,
                "dinner": menu_in.dinner
            }
        ).returning(MessMenu)
        
        result = await self.db.execute(stmt)
        return result.scalar_one()

    # --- Reaction Operations ---
    async def get_reaction(self, menu_id: int, user_id: int) -> Optional[MenuReaction]:
        stmt = select(MenuReaction).where(
            and_(
                MenuReaction.menu_id == menu_id, 
                MenuReaction.user_id == user_id,
                MenuReaction.is_deleted == False
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def add_reaction(self, reaction_in: ReactionCreate, menu_id: int, user_id: int) -> MenuReaction:
        stmt = select(MenuReaction).where(
            and_(MenuReaction.menu_id == menu_id, MenuReaction.user_id == user_id)
        )
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            if existing.is_deleted:
                existing.is_deleted = False
                existing.reaction = reaction_in.reaction
                existing.comment = reaction_in.comment
                existing.updated_at = func.now()
                return existing
            else:
                return existing

        new_reaction = MenuReaction(
            menu_id=menu_id,
            user_id=user_id,
            reaction=reaction_in.reaction,
            comment=reaction_in.comment
        )
        self.db.add(new_reaction)
        return new_reaction

    async def update_reaction(self, reaction: MenuReaction, update_in: ReactionUpdate) -> MenuReaction:
        if update_in.reaction:
            reaction.reaction = update_in.reaction
        if update_in.comment is not None:
            reaction.comment = update_in.comment
        return reaction

    async def delete_reaction(self, reaction: MenuReaction) -> None:
        reaction.is_deleted = True

    async def get_reactions_for_menu(self, menu_id: int, skip: int = 0, limit: int = 100) -> List[MenuReaction]:
        stmt = select(MenuReaction).where(
            and_(MenuReaction.menu_id == menu_id, MenuReaction.is_deleted == False)
        ).offset(skip).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
