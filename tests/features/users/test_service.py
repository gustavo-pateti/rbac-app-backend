# tests/features/users/test_service.py
import pytest
from sqlalchemy.exc import IntegrityError
from app.features.users.service import UserService
from app.features.users.models import Role, User
from app.features.users.schemas import UserUpdate
from app.core.security import verify_password
from app.core.roles import RoleName

# ============================================================================
# TEST: get_by_email()
# ============================================================================

async def test_get_by_email_user_exists(db_session):
    """Verify that get_by_email retrieves an existing user with roles."""
    # Setup
    role = Role(name=RoleName.READER.value, description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user_created = User(email="exists@test.com", hashed_password="hash")
    user_created.roles = [role]
    db_session.add(user_created)
    await db_session.commit()
    
    # Test
    user = await UserService.get_by_email(db_session, email="exists@test.com")
    
    assert user is not None
    assert user.email == "exists@test.com"
    assert len(user.roles) > 0
    assert user.roles[0].name == RoleName.READER

async def test_get_by_email_user_not_found(db_session):
    """Verify that get_by_email returns None when user doesn't exist."""
    user = await UserService.get_by_email(db_session, email="nonexistent@test.com")
    assert user is None

# ============================================================================
# TEST: create()
# ============================================================================

async def test_create_user_logic(db_session):
    """Ensure UserService creates users with correct roles and hashed passwords."""
    # Setup: Create required default role
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()

    email = "service_test@example.com"
    user = await UserService.create(db_session, email=email, password="password123")
    
    assert user.email == email
    assert user.hashed_password != "password123"
    assert verify_password("password123", user.hashed_password)
    assert user.roles[0].name == RoleName.READER

async def test_create_user_missing_default_role(db_session):
    """Verify that create raises ValueError if default 'Reader' role doesn't exist."""
    # No role setup - should fail
    with pytest.raises(ValueError, match="Default role 'Reader' not found"):
        await UserService.create(db_session, email="test@example.com", password="password123")

# ============================================================================
# TEST: authenticate()
# ============================================================================

async def test_authenticate_success(db_session):
    """Verify successful authentication with correct credentials."""
    # Setup
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    email = "auth_success@test.com"
    password = "correct_password123"
    await UserService.create(db_session, email=email, password=password)
    
    # Test
    user = await UserService.authenticate(db_session, email=email, password=password)
    
    assert user is not None
    assert user.email == email

async def test_authenticate_wrong_password(db_session):
    """Verify authentication fails with incorrect password."""
    # Setup
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    email = "auth_wrong_pwd@test.com"
    await UserService.create(db_session, email=email, password="correct_password")
    
    # Test
    user = await UserService.authenticate(db_session, email=email, password="wrong_password")
    assert user is None

async def test_authenticate_user_not_found(db_session):
    """Verify authentication fails when user doesn't exist."""
    user = await UserService.authenticate(db_session, email="nonexistent@test.com", password="anypassword")
    assert user is None

# ============================================================================
# TEST: get_all()
# ============================================================================

async def test_get_all_users(db_session):
    """Verify get_all returns paginated list of users with roles."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    # Create 3 users
    for i in range(3):
        user = User(email=f"user{i}@test.com", hashed_password="hash")
        user.roles = [role]
        db_session.add(user)
    await db_session.commit()
    
    # Test
    users = await UserService.get_all(db_session, skip=0, limit=10)
    
    assert len(users) == 3
    assert all(len(u.roles) > 0 for u in users)

async def test_get_all_pagination(db_session):
    """Verify pagination works correctly (skip/limit)."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    # Create 5 users
    for i in range(5):
        user = User(email=f"paginated{i}@test.com", hashed_password="hash")
        user.roles = [role]
        db_session.add(user)
    await db_session.commit()
    
    # Test pagination
    page1 = await UserService.get_all(db_session, skip=0, limit=2)
    page2 = await UserService.get_all(db_session, skip=2, limit=2)
    page3 = await UserService.get_all(db_session, skip=4, limit=2)
    
    assert len(page1) == 2
    assert len(page2) == 2
    assert len(page3) == 1
    assert page1[0].email != page2[0].email

async def test_get_all_empty(db_session):
    """Verify get_all returns empty list when no users exist."""
    users = await UserService.get_all(db_session, skip=0, limit=10)
    assert len(users) == 0

# ============================================================================
# TEST: update()
# ============================================================================

async def test_update_user_email(db_session):
    """Verify user email can be updated."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="old@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Test
    update_data = UserUpdate(email="new@test.com")
    updated_user = await UserService.update(db_session, user_id=user.id, schema=update_data)
    
    assert updated_user is not None
    assert updated_user.email == "new@test.com"

async def test_update_user_is_active(db_session):
    """Verify user is_active status can be updated."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="active@test.com", hashed_password="hash", is_active=True)
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Test
    update_data = UserUpdate(is_active=False)
    updated_user = await UserService.update(db_session, user_id=user.id, schema=update_data)
    
    assert updated_user is not None
    assert updated_user.is_active is False

async def test_update_user_multiple_fields(db_session):
    """Verify multiple fields can be updated at once."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="multi@test.com", hashed_password="hash", is_active=True)
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Test
    update_data = UserUpdate(email="newemail@test.com", is_active=False)
    updated_user = await UserService.update(db_session, user_id=user.id, schema=update_data)
    
    assert updated_user.email == "newemail@test.com"
    assert updated_user.is_active is False

async def test_update_user_exclude_unset(db_session):
    """Verify that exclude_unset=True doesn't overwrite with None."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="exclude@test.com", hashed_password="hash", is_active=True)
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    original_email = user.email
    
    # Test: update only is_active, leave email unchanged
    update_data = UserUpdate(is_active=False)
    updated_user = await UserService.update(db_session, user_id=user.id, schema=update_data)
    
    assert updated_user.email == original_email  # Should not be overwritten
    assert updated_user.is_active is False

async def test_update_user_not_found(db_session):
    """Verify update returns None when user doesn't exist."""
    update_data = UserUpdate(email="new@test.com")
    updated_user = await UserService.update(db_session, user_id=9999, schema=update_data)
    assert updated_user is None

# ============================================================================
# TEST: toggle_active()
# ============================================================================

async def test_toggle_active_deactivate(db_session):
    """Verify user can be deactivated."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="deactivate@test.com", hashed_password="hash", is_active=True)
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Test
    success = await UserService.toggle_active(db_session, user_id=user.id, active=False)
    
    assert success is True
    
    # Verify state change
    user_refreshed = await UserService.get_by_email(db_session, email="deactivate@test.com")
    assert user_refreshed.is_active is False

async def test_toggle_active_reactivate(db_session):
    """Verify user can be reactivated."""
    # Setup
    role = Role(name="Reader", description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="reactivate@test.com", hashed_password="hash", is_active=False)
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Test
    success = await UserService.toggle_active(db_session, user_id=user.id, active=True)
    
    assert success is True
    
    # Verify state change
    user_refreshed = await UserService.get_by_email(db_session, email="reactivate@test.com")
    assert user_refreshed.is_active is True

async def test_toggle_active_user_not_found(db_session):
    """Verify toggle_active returns False when user doesn't exist."""
    success = await UserService.toggle_active(db_session, user_id=9999, active=False)
    assert success is False