# scripts/seed_users.py
import asyncio
import sys
import os

# --- Path Configuration ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.features.users.models import User, Role
from app.core.roles import RoleName
from app.core.security import get_password_hash
from sqlalchemy import select

async def seed_users() -> None:
    """
    Seeds the database with sample users, each assigned to a different role.
    Ensures idempotency by checking for existing users.
    """
    print("[INFO] Starting database seeding process for Users...")
    
    # Sample users with roles
    user_definitions = [
        {
            "email": "reader@example.com",
            "password": "password123",  # Use a strong password in production
            "role_name": RoleName.READER.value  # "Reader"
        },
        {
            "email": "writer@example.com",
            "password": "password123",
            "role_name": RoleName.WRITER.value  # "Writer"
        },
        {
            "email": "admin@example.com",
            "password": "password123",
            "role_name": RoleName.ADMIN.value  # "Admin"
        }
    ]
    
    async with SessionLocal() as session:
        for user_def in user_definitions:
            email = user_def["email"]
            hashed_password = get_password_hash(user_def["password"])
            role_name = user_def["role_name"]
            
            # Check if user already exists
            query_user = select(User).filter(User.email == email)
            result_user = await session.execute(query_user)
            existing_user = result_user.scalars().first()
            
            if existing_user:
                print(f"[-] User already exists: {email} (Skipping)")
                continue
            
            # Get the role by name
            query_role = select(Role).filter(Role.name == role_name)
            result_role = await session.execute(query_role)
            role = result_role.scalars().first()
            
            if not role:
                print(f"[ERROR] Role '{role_name}' not found. Run seed_roles.py first.")
                continue
            
            # Create new user
            new_user = User(
                email=email,
                hashed_password=hashed_password,
                is_active=True,
                roles=[role]  # Assign the role via the relationship
            )
            session.add(new_user)
            print(f"[+] User created: {email} with role '{role_name}'")
        
        try:
            await session.commit()
            print("[SUCCESS] User seeding completed.")
        except Exception as e:
            await session.rollback()
            print(f"[ERROR] Failed to seed users: {e}")
            raise

# Run the seeding function
if __name__ == "__main__":
    asyncio.run(seed_users())