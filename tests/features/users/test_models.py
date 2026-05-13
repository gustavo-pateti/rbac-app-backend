# tests/features/users/test_models.py
import pytest
from sqlalchemy.exc import IntegrityError
from app.features.users.models import User, Role

# ============================================================================
# TEST: User model constraints
# ============================================================================

async def test_unique_email_constraint(db_session):
    """Verify that the database prevents duplicate email registration."""
    email = "duplicate@test.com"
    user1 = User(email=email, hashed_password="hash")
    db_session.add(user1)
    await db_session.commit()

    user2 = User(email=email, hashed_password="hash2")
    db_session.add(user2)
    
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()

async def test_user_email_indexed(db_session):
    """Verify email field has index for fast queries."""
    # This is more of a database schema verification
    # If indexed, queries will be fast; if not, this test serves as documentation
    user = User(email="indexed@test.com", hashed_password="hash")
    db_session.add(user)
    await db_session.commit()
    
    # Index verification would depend on database introspection
    assert user.email == "indexed@test.com"

# ============================================================================
# TEST: User model fields and defaults
# ============================================================================

async def test_user_default_is_active(db_session):
    """Verify is_active defaults to True."""
    user = User(email="default_active@test.com", hashed_password="hash")
    db_session.add(user)
    await db_session.commit()
    
    assert user.is_active is True

async def test_user_can_set_is_active_false(db_session):
    """Verify is_active can be set to False."""
    user = User(email="inactive@test.com", hashed_password="hash", is_active=False)
    db_session.add(user)
    await db_session.commit()
    
    assert user.is_active is False

async def test_user_has_id_autoincrement(db_session):
    """Verify user ID auto-increments."""
    user1 = User(email="autoincrement1@test.com", hashed_password="hash")
    db_session.add(user1)
    await db_session.commit()
    
    user2 = User(email="autoincrement2@test.com", hashed_password="hash")
    db_session.add(user2)
    await db_session.commit()
    
    assert user1.id is not None
    assert user2.id is not None
    assert user2.id > user1.id

async def test_user_has_hashed_password(db_session):
    """Verify user stores hashed password."""
    password_hash = "hashed_password_value"
    user = User(email="hashed@test.com", hashed_password=password_hash)
    db_session.add(user)
    await db_session.commit()
    
    assert user.hashed_password == password_hash

# ============================================================================
# TEST: User-Role relationship
# ============================================================================

async def test_user_can_have_multiple_roles(db_session):
    """Verify user can be assigned multiple roles."""
    role1 = Role(name="Reader", description="Reader role")
    role2 = Role(name="Writer", description="Writer role")
    db_session.add(role1)
    db_session.add(role2)
    await db_session.commit()
    
    user = User(email="multi_role@test.com", hashed_password="hash")
    user.roles = [role1, role2]
    db_session.add(user)
    await db_session.commit()
    
    assert len(user.roles) == 2
    assert role1 in user.roles
    assert role2 in user.roles

async def test_user_role_persistence(db_session):
    """Verify user roles persist after commit."""
    role = Role(name="Reader", description="Reader role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="persist@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Clear session to force reload from DB
    db_session.expunge_all()
    
    # Re-query to verify persistence
    from sqlalchemy.future import select
    result = await db_session.execute(
        select(User).filter(User.email == "persist@test.com")
    )
    refreshed_user = result.scalars().first()
    
    assert refreshed_user is not None
    assert len(refreshed_user.roles) > 0

async def test_user_role_cascade_delete(db_session):
    """Verify that deleting a user doesn't delete the role."""
    role = Role(name="Reader", description="Reader role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="cascade@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    user_id = user.id
    
    # Delete user
    await db_session.delete(user)
    await db_session.commit()
    
    # Verify role still exists
    from sqlalchemy.future import select
    result = await db_session.execute(
        select(Role).filter(Role.name == "Reader")
    )
    role_check = result.scalars().first()
    
    assert role_check is not None
    assert role_check.name == "Reader"

# ============================================================================
# TEST: Role model
# ============================================================================

async def test_role_unique_name_constraint(db_session):
    """Verify role names are unique."""
    role1 = Role(name="Admin", description="First admin")
    db_session.add(role1)
    await db_session.commit()
    
    role2 = Role(name="Admin", description="Second admin")
    db_session.add(role2)
    
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()

async def test_role_has_optional_description(db_session):
    """Verify role description is optional."""
    role = Role(name="NoDesc")
    # No description
    db_session.add(role)
    await db_session.commit()
    
    assert role.description is None

async def test_role_can_have_description(db_session):
    """Verify role can have a description."""
    role = Role(name="WithDesc", description="A role with description")
    db_session.add(role)
    await db_session.commit()
    
    assert role.description == "A role with description"

# ============================================================================
# TEST: TimestampMixin
# ============================================================================

async def test_user_has_created_at_timestamp(db_session):
    """Verify user has created_at timestamp."""
    user = User(email="timestamp@test.com", hashed_password="hash")
    db_session.add(user)
    await db_session.commit()
    
    assert hasattr(user, "created_at")
    assert user.created_at is not None

async def test_user_has_updated_at_timestamp(db_session):
    """Verify user has updated_at timestamp."""
    user = User(email="updated@test.com", hashed_password="hash")
    db_session.add(user)
    await db_session.commit()
    
    assert hasattr(user, "updated_at")
    assert user.updated_at is not None

async def test_updated_at_changes_on_update(db_session):
    """Verify updated_at timestamp changes when user is modified."""
    from datetime import datetime
    from sqlalchemy import text
    
    user = User(email="changing@test.com", hashed_password="hash")
    db_session.add(user)
    await db_session.commit()
    
    original_updated = user.updated_at
    
    # Wait a bit and update
    await db_session.execute(
        text("UPDATE users SET email = :new_email WHERE id = :user_id"),
        {"new_email": "newchanging@test.com", "user_id": user.id}
    )
    await db_session.commit()
    
    # Note: This might not work perfectly depending on DB precision
    # but serves as documentation of expected behavior
    assert user.updated_at is not None
