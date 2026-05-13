# tests/core/test_permissions.py
import pytest
from fastapi import status, HTTPException
from app.core.permissions import has_permission, ROLE_PERMISSIONS
from app.core.roles import RoleName
from app.features.auth.service import get_user_permissions
from app.features.users.models import Role
from app.features.auth.dependencies import PermissionChecker
from app.features.users.models import User

# ============================================================================
# TEST: ROLE_PERMISSIONS constant
# ============================================================================

def test_role_permissions_reader():
    """Verify Reader role has correct permissions."""
    assert "book:read" in ROLE_PERMISSIONS[RoleName.READER]
    assert "comment:create" in ROLE_PERMISSIONS[RoleName.READER]

def test_role_permissions_writer():
    """Verify Writer role has correct permissions."""
    assert "book:read" in ROLE_PERMISSIONS[RoleName.WRITER]
    assert "book:create" in ROLE_PERMISSIONS[RoleName.WRITER]
    assert "chapter:create" in ROLE_PERMISSIONS[RoleName.WRITER]
    assert "chapter:edit" in ROLE_PERMISSIONS[RoleName.WRITER]
    assert "comment:create" in ROLE_PERMISSIONS[RoleName.WRITER]

def test_role_permissions_admin():
    """Verify Admin role has wildcard permission."""
    assert "*" in ROLE_PERMISSIONS[RoleName.ADMIN]

# ============================================================================
# TEST: get_user_permissions()
# ============================================================================

def test_get_user_permissions_reader():
    """Verify get_user_permissions returns correct permissions for Reader."""
    reader_role = type('Role', (), {'name': RoleName.READER})()
    permissions = get_user_permissions([reader_role])
    
    assert "book:read" in permissions
    assert "comment:create" in permissions
    assert "club:join" in permissions
    assert "annotation:create" in permissions
    assert len(permissions) == 4

def test_get_user_permissions_writer():
    """Verify get_user_permissions returns correct permissions for Writer."""
    writer_role = type('Role', (), {'name': RoleName.WRITER})()
    permissions = get_user_permissions([writer_role])
    
    assert "book:read" in permissions
    assert "book:create" in permissions
    assert "book:write" in permissions
    assert "book:publish" in permissions
    assert "chapter:create" in permissions
    assert "chapter:edit" in permissions
    assert "comment:create" in permissions
    assert "club:create" in permissions
    assert len(permissions) == 8

def test_get_user_permissions_admin():
    """Verify get_user_permissions returns wildcard for Admin."""
    admin_role = type('Role', (), {'name': RoleName.ADMIN})()
    permissions = get_user_permissions([admin_role])
    
    assert "*" in permissions
    assert len(permissions) == 1

def test_get_user_permissions_multiple_roles():
    """Verify get_user_permissions merges permissions from multiple roles."""
    reader_role = type('Role', (), {'name': RoleName.READER})()
    writer_role = type('Role', (), {'name': RoleName.WRITER})()
    
    permissions = get_user_permissions([reader_role, writer_role])
    
    # Should have union of Reader and Writer permissions
    assert "book:read" in permissions
    assert "comment:create" in permissions
    assert "book:create" in permissions
    assert "chapter:create" in permissions
    assert "chapter:edit" in permissions

def test_get_user_permissions_admin_overrides():
    """Verify wildcard permission appears when Admin role is present."""
    reader_role = type('Role', (), {'name': RoleName.READER})()
    admin_role = type('Role', (), {'name': RoleName.ADMIN})()
    
    permissions = get_user_permissions([reader_role, admin_role])
    
    # Should have wildcard due to Admin role
    assert "*" in permissions

def test_get_user_permissions_unknown_role():
    """Verify get_user_permissions handles unknown roles gracefully."""
    unknown_role = type('Role', (), {'name': 'UnknownRole'})()
    permissions = get_user_permissions([unknown_role])
    
    # Should return empty list for unknown role
    assert len(permissions) == 0

# ============================================================================
# TEST: has_permission()
# ============================================================================

def test_has_permission_all_of_all_granted():
    """Verify has_permission returns True when user has all required permissions (AND)."""
    user_roles = [RoleName.WRITER]
    required_perms = ["book:create", "chapter:create"]
    
    result = has_permission(user_roles, required_perms, any_of=False)
    assert result is True

def test_has_permission_all_of_missing_one():
    """Verify has_permission returns False when user is missing one permission (AND)."""
    user_roles = [RoleName.READER]
    required_perms = ["book:create", "book:read"]  # Reader doesn't have book:create
    
    result = has_permission(user_roles, required_perms, any_of=False)
    assert result is False

def test_has_permission_any_of_has_one():
    """Verify has_permission returns True when user has at least one permission (OR)."""
    user_roles = [RoleName.READER]
    required_perms = ["book:create", "book:read"]  # Reader has book:read
    
    result = has_permission(user_roles, required_perms, any_of=True)
    assert result is True

def test_has_permission_any_of_has_none():
    """Verify has_permission returns False when user has no required permissions (OR)."""
    user_roles = [RoleName.READER]
    required_perms = ["book:create", "chapter:create"]  # Reader has neither
    
    result = has_permission(user_roles, required_perms, any_of=True)
    assert result is False

def test_has_permission_admin_wildcard():
    """Verify Admin role grants all permissions."""
    user_roles = [RoleName.ADMIN]
    required_perms = ["book:create", "anything:else"]
    
    result = has_permission(user_roles, required_perms, any_of=False)
    assert result is True

def test_has_permission_multiple_roles():
    """Verify has_permission checks all user roles."""
    user_roles = [RoleName.READER, RoleName.WRITER]
    required_perms = ["book:create"]  # Only Writer has this
    
    result = has_permission(user_roles, required_perms, any_of=False)
    assert result is True

def test_has_permission_empty_required_perms():
    """Verify has_permission with empty required permissions."""
    user_roles = ["Reader"]
    required_perms = []
    
    # With AND logic: all([]) = True
    result = has_permission(user_roles, required_perms, any_of=False)
    assert result is True

# ============================================================================
# TEST: PermissionChecker dependency
# ============================================================================

@pytest.mark.asyncio
async def test_permission_checker_single_permission_granted(db_session):
    """Verify PermissionChecker passes when user has required permission."""
    # Setup
    role = Role(name=RoleName.WRITER.value, description="Writer role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="writer@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Create checker
    checker = PermissionChecker("book:create")
    
    # Should not raise
    result = checker(user)
    assert result == user

@pytest.mark.asyncio
async def test_permission_checker_single_permission_denied(db_session):
    """Verify PermissionChecker raises 403 when user lacks permission."""
    # Setup
    role = Role(name=RoleName.READER.value, description="Reader role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="reader@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Create checker
    checker = PermissionChecker("book:create")
    
    # Should raise 403
    with pytest.raises(HTTPException) as exc_info:
        checker(user)
    
    assert exc_info.value.status_code == 403

@pytest.mark.asyncio
async def test_permission_checker_multiple_permissions_all_of(db_session):
    """Verify PermissionChecker with multiple permissions (AND logic)."""
    # Setup
    role = Role(name=RoleName.WRITER.value, description="Writer role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="writer@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Create checker requiring both permissions
    checker = PermissionChecker(["book:create", "chapter:create"], any_of=False)
    
    # Should not raise - Writer has both
    result = checker(user)
    assert result == user

@pytest.mark.asyncio
async def test_permission_checker_multiple_permissions_any_of(db_session):
    """Verify PermissionChecker with multiple permissions (OR logic)."""
    # Setup
    role = Role(name=RoleName.READER.value, description="Reader role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="reader@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Create checker with OR logic
    checker = PermissionChecker(
        ["book:create", "book:read"],  # Reader has book:read
        any_of=True
    )
    
    # Should not raise - Reader has at least one
    result = checker(user)
    assert result == user

@pytest.mark.asyncio
async def test_permission_checker_admin_wildcard(db_session):
    """Verify PermissionChecker allows Admin to access anything."""
    # Setup
    role = Role(name=RoleName.ADMIN.value, description="Admin role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="admin@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Create checker for any permissions
    checker = PermissionChecker("anything:goes")
    
    # Should not raise - Admin has wildcard
    result = checker(user)
    assert result == user

@pytest.mark.asyncio
async def test_permission_checker_error_message(db_session):
    """Verify PermissionChecker error message includes missing permissions."""
    # Setup
    role = Role(name=RoleName.READER.value, description="Reader role")
    db_session.add(role)
    await db_session.commit()
    
    user = User(email="reader@test.com", hashed_password="hash")
    user.roles = [role]
    db_session.add(user)
    await db_session.commit()
    
    # Create checker
    checker = PermissionChecker(["book:create", "chapter:create"], any_of=False)
    
    # Check error message
    with pytest.raises(HTTPException) as exc_info:
        checker(user)
    
    error_detail = str(exc_info.value.detail)
    assert "book:create" in error_detail or "chapter:create" in error_detail
