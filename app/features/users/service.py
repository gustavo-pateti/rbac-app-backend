# app/features/users/service.py
from sqlalchemy.future import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from typing import List, Optional, Sequence
from app.features.users.models import User, Role
from app.features.users.schemas import UserUpdate
from app.core.security import verify_password, get_password_hash
from app.core.roles import RoleName

class UserService:
    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> User | None:
        """
        Fetch a user by email with eager loaded roles.
        """
        query = (
            select(User)
            .filter(User.email == email)
            .options(selectinload(User.roles)) 
        )
        result = await db.execute(query)
        return result.scalars().first()

    @staticmethod
    async def create(db: AsyncSession, email: str, password: str) -> User:
        """
        Create a new user with the default role from the Enum.
        """
        # 2. Use RoleName.READER instead of "Reader"
        role_result = await db.execute(
            select(Role).filter(Role.name == RoleName.READER)
        )
        default_role = role_result.scalars().first()
        
        if not default_role:
            raise ValueError(f"Default role '{RoleName.READER.value}' not found in database.")

        hashed_pwd = get_password_hash(password)
        
        new_user = User(
            email=email, 
            hashed_password=hashed_pwd, 
            roles=[default_role]
        )
        
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        return new_user

    @staticmethod
    async def authenticate(db: AsyncSession, email: str, password: str) -> User | None:
        """
        Authenticate a user by email and password.
        """
        user = await UserService.get_by_email(db, email)
        if not user or not verify_password(password, user.hashed_password):
            return None
        return user

    # --- Administrative Methods ---

    @staticmethod
    async def get_all(db: AsyncSession, skip: int = 0, limit: int = 10) -> Sequence[User]:
        """
        Retrieve a paginated list of users including their roles for the admin panel.
        """
        query = (
            select(User)
            .options(selectinload(User.roles)) # Important for UserResponse schema
            .offset(skip)
            .limit(limit)
        )
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def update(db: AsyncSession, user_id: int, schema: UserUpdate) -> Optional[User]:
        """
        Update user fields and handle role synchronization if provided.
        """
        query = (
            select(User)
            .filter(User.id == user_id)
            .options(selectinload(User.roles))
        )
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if user:
            update_data = schema.model_dump(exclude_unset=True)

            if "roles" in update_data:
                role_names = update_data.pop("roles")
                # Fetch Role objects matching the requested RoleNames
                role_query = select(Role).filter(Role.name.in_(role_names))
                role_result = await db.execute(role_query)
                user.roles = list(role_result.scalars().all())

            # Update remaining basic fields
            for key, value in update_data.items():
                setattr(user, key, value)
            
            await db.commit()
            await db.refresh(user)
        return user

    @staticmethod
    async def toggle_active(db: AsyncSession, user_id: int, active: bool) -> bool:
        """
        Enable or disable a user account (Soft Delete logic).
        Returns True if successful, False if user not found.
        """
        query = select(User).filter(User.id == user_id)
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if user:
            user.is_active = active
            await db.commit()
            return True
        return False