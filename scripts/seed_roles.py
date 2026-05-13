# scripts/seed_roles.py
import asyncio
import sys
import os

# --- Path Configuration ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal 
from app.features.users.models import Role
from app.core.roles import RoleName
from sqlalchemy import select

async def seed_roles() -> None:
    """
    Seeds the database using the RoleName Enum as the source of truth.
    Ensures that the database roles always match the application logic.
    """
    print("[INFO] Starting database seeding process for Roles...")
    
    # Define descriptions mapped to our Enum keys
    role_definitions = {
        RoleName.READER: "Standard user with read-only access to most features.",
        RoleName.WRITER: "Creator role allowed to publish and manage their own content.",
        RoleName.ADMIN: "Superuser with full access to system management and permissions."
    }
    
    async with SessionLocal() as session:
        for role_enum in RoleName:
            # Get the string value from the Enum
            role_name = role_enum.value
            description = role_definitions.get(role_enum, "System Role")

            # Idempotency check using the Enum value
            query = select(Role).filter(Role.name == role_name)
            result = await session.execute(query)
            existing_role = result.scalars().first()
            
            if not existing_role:
                new_role = Role(
                    name=role_name, 
                    description=description
                )
                session.add(new_role)
                print(f"[+] Role created from Enum: {role_name}")
            else:
                print(f"[-] Role already exists: {role_name} (Skipping)")
        
        try:
            await session.commit()
            print("[SUCCESS] Roles seeded successfully.")
        except Exception as e:
            await session.rollback()
            print(f"[ERROR] Failed to seed roles: {e}")

if __name__ == "__main__":
    asyncio.run(seed_roles())