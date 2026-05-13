# tests/features/users/test_user_router.py
import pytest
from fastapi import status
from app.features.users.models import Role, User
from app.core.config import settings
from app.core.security import get_password_hash
from app.core.roles import RoleName

API_PREFIX = settings.API_V1_STR

# ============================================================================
# Helper: Create an admin user and get their token
# ============================================================================

async def create_admin_with_token(client, db_session):
    """Helper to create an admin user and return their token."""
    # Setup roles
    reader_role = Role(name=RoleName.READER.value, description="Default role")
    admin_role = Role(name=RoleName.ADMIN.value, description="Admin role")
    db_session.add(reader_role)
    db_session.add(admin_role)
    await db_session.commit()
    
    # Create admin user
    admin_email = "admin@test.com"
    admin_pwd = "admin_password123"
    admin_user = User(
        email=admin_email,
        hashed_password=get_password_hash(admin_pwd),
        is_active=True
    )
    admin_user.roles = [admin_role]
    db_session.add(admin_user)
    await db_session.commit()
    
    # Get token
    login_data = {"username": admin_email, "password": admin_pwd}
    response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    token = response.json()["access_token"]
    
    return token, admin_user

# ============================================================================
# TEST: GET /users - List users (admin only)
# ============================================================================

async def test_read_users_success(client, db_session):
    """Verify admin can retrieve list of users with pagination."""
    # Setup
    token, admin_user = await create_admin_with_token(client, db_session)
    
    # Create test users
    from sqlalchemy.future import select
    role_result = await db_session.execute(select(Role).filter(Role.name == RoleName.READER))
    reader_role = role_result.scalars().first()
    
    for i in range(3):
        user = User(email=f"user{i}@test.com", hashed_password="hash", is_active=True)
        user.roles = [reader_role]
        db_session.add(user)
    await db_session.commit()
    
    # Test
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get(f"{API_PREFIX}/users", headers=headers)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert all("email" in user for user in data)
    assert all("roles" in user for user in data)
    assert all("permissions" in user for user in data)

async def test_read_users_pagination(client, db_session):
    """Verify pagination works for user list."""
    token, admin_user = await create_admin_with_token(client, db_session)
    
    # Create 5 users
    from sqlalchemy.future import select
    role_result = await db_session.execute(select(Role).filter(Role.name == RoleName.READER))
    reader_role = role_result.scalars().first()
    
    for i in range(5):
        user = User(email=f"paginated_user{i}@test.com", hashed_password="hash")
        user.roles = [reader_role]
        db_session.add(user)
    await db_session.commit()
    
    # Test with skip and limit
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get(f"{API_PREFIX}/users?skip=0&limit=2", headers=headers)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert len(data) == 2

async def test_read_users_unauthorized(client):
    """Verify unauthorized request returns 401."""
    response = await client.get(f"{API_PREFIX}/users")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

async def test_read_users_forbidden(client, db_session):
    """Verify non-admin user cannot list users (403)."""
    # Setup: Create reader user and get token
    reader_role = Role(name="Reader", description="Default role")
    db_session.add(reader_role)
    await db_session.commit()
    
    email = "reader@test.com"
    pwd = "password123"
    await client.post(
        f"{API_PREFIX}/auth/register",
        json={"email": email, "password": pwd}
    )
    
    login_data = {"username": email, "password": pwd}
    login_response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    token = login_response.json()["access_token"]
    
    # Try to list users
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get(f"{API_PREFIX}/users", headers=headers)
    
    assert response.status_code == status.HTTP_403_FORBIDDEN

# ============================================================================
# TEST: PATCH /users/{user_id} - Update user (admin only)
# ============================================================================

async def test_update_user_email_success(client, db_session):
    """Verify admin can update another user's email."""
    token, admin_user = await create_admin_with_token(client, db_session)
    
    # Create a target user
    from sqlalchemy.future import select
    role_result = await db_session.execute(select(Role).filter(Role.name == "Reader"))
    reader_role = role_result.scalars().first()
    
    target_user = User(email="target@test.com", hashed_password="hash")
    target_user.roles = [reader_role]
    db_session.add(target_user)
    await db_session.commit()
    
    # Test update
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.patch(
        f"{API_PREFIX}/users/{target_user.id}",
        json={"email": "newtarget@test.com"},
        headers=headers
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "newtarget@test.com"

async def test_update_user_is_active_success(client, db_session):
    """Verify admin can toggle user's is_active status."""
    token, admin_user = await create_admin_with_token(client, db_session)
    
    # Create a target user
    from sqlalchemy.future import select
    role_result = await db_session.execute(select(Role).filter(Role.name == "Reader"))
    reader_role = role_result.scalars().first()
    
    target_user = User(email="active_target@test.com", hashed_password="hash", is_active=True)
    target_user.roles = [reader_role]
    db_session.add(target_user)
    await db_session.commit()
    
    # Test update
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.patch(
        f"{API_PREFIX}/users/{target_user.id}",
        json={"is_active": False},
        headers=headers
    )
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["is_active"] is False

async def test_update_user_not_found(client, db_session):
    """Verify 404 when trying to update non-existent user."""
    token, admin_user = await create_admin_with_token(client, db_session)
    
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.patch(
        f"{API_PREFIX}/users/9999",
        json={"email": "new@test.com"},
        headers=headers
    )
    
    assert response.status_code == status.HTTP_404_NOT_FOUND

async def test_update_user_unauthorized(client):
    """Verify unauthorized request returns 401."""
    response = await client.patch(
        f"{API_PREFIX}/users/1",
        json={"email": "new@test.com"}
    )
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

async def test_update_user_forbidden(client, db_session):
    """Verify non-admin cannot update users."""
    # Create reader user
    reader_role = Role(name="Reader", description="Default role")
    db_session.add(reader_role)
    await db_session.commit()
    
    email = "reader@test.com"
    pwd = "password123"
    await client.post(
        f"{API_PREFIX}/auth/register",
        json={"email": email, "password": pwd}
    )
    
    login_data = {"username": email, "password": pwd}
    login_response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    token = login_response.json()["access_token"]
    
    # Try to update
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.patch(
        f"{API_PREFIX}/users/1",
        json={"email": "new@test.com"},
        headers=headers
    )
    
    assert response.status_code == status.HTTP_403_FORBIDDEN

# ============================================================================
# TEST: DELETE /users/{user_id} - Deactivate user (soft delete, admin only)
# ============================================================================

async def test_disable_user_success(client, db_session):
    """Verify admin can deactivate a user."""
    token, admin_user = await create_admin_with_token(client, db_session)
    
    # Create a target user
    from sqlalchemy.future import select
    role_result = await db_session.execute(select(Role).filter(Role.name == "Reader"))
    reader_role = role_result.scalars().first()
    
    target_user = User(email="disable_target@test.com", hashed_password="hash", is_active=True)
    target_user.roles = [reader_role]
    db_session.add(target_user)
    await db_session.commit()
    
    # Test delete
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.delete(f"{API_PREFIX}/users/{target_user.id}", headers=headers)
    
    assert response.status_code == status.HTTP_204_NO_CONTENT
    
    # Verify user is deactivated
    user_check = await db_session.execute(
        select(User).filter(User.id == target_user.id)
    )
    deactivated_user = user_check.scalars().first()
    assert deactivated_user.is_active is False

async def test_disable_user_not_found(client, db_session):
    """Verify 404 when trying to delete non-existent user."""
    token, admin_user = await create_admin_with_token(client, db_session)
    
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.delete(f"{API_PREFIX}/users/9999", headers=headers)
    
    assert response.status_code == status.HTTP_404_NOT_FOUND

async def test_disable_user_unauthorized(client):
    """Verify unauthorized request returns 401."""
    response = await client.delete(f"{API_PREFIX}/users/1")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

async def test_disable_user_forbidden(client, db_session):
    """Verify non-admin cannot delete users."""
    # Create reader user
    reader_role = Role(name="Reader", description="Default role")
    db_session.add(reader_role)
    await db_session.commit()
    
    email = "reader@test.com"
    pwd = "password123"
    await client.post(
        f"{API_PREFIX}/auth/register",
        json={"email": email, "password": pwd}
    )
    
    login_data = {"username": email, "password": pwd}
    login_response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    token = login_response.json()["access_token"]
    
    # Try to delete
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.delete(f"{API_PREFIX}/users/1", headers=headers)
    
    assert response.status_code == status.HTTP_403_FORBIDDEN
