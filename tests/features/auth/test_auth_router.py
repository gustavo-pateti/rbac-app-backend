# tests/features/auth/test_auth_router.py
import pytest
from fastapi import status
from app.features.users.models import Role
from app.core.config import settings
from app.core.security import get_password_hash
from app.core.roles import RoleName
from jose import jwt
from datetime import datetime, timedelta, timezone

# Definimos el prefijo base usando tu configuración
API_PREFIX = settings.API_V1_STR

# ============================================================================
# TEST: POST /auth/register
# ============================================================================

async def test_register_success(client, db_session):
    """
    Test successful user registration.
    Target URL: /api/v1/auth/register
    """
    # Setup: Role is required by UserService.create
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()

    payload = {"email": "router_test@example.com", "password": "securePassword123"}
    
    # Construimos la URL usando el prefijo de versión y el del router
    response = await client.post(f"{API_PREFIX}/auth/register", json=payload)
    
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["email"] == payload["email"]
    assert RoleName.READER in data["roles"]

async def test_register_duplicate_email(client, db_session):
    """
    Test registration fails if email exists.
    """
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    payload = {"email": "duplicate@test.com", "password": "password123"}
    # Primer registro
    await client.post(f"{API_PREFIX}/auth/register", json=payload)
    
    # Segundo intento
    response = await client.post(f"{API_PREFIX}/auth/register", json=payload)
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "already registered" in response.json()["detail"].lower()

async def test_register_invalid_password_too_short(client, db_session):
    """Verify registration fails with password < 8 characters."""
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    payload = {"email": "shortpwd@test.com", "password": "short"}
    response = await client.post(f"{API_PREFIX}/auth/register", json=payload)
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

async def test_register_invalid_email_format(client, db_session):
    """Verify registration fails with invalid email format."""
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    payload = {"email": "notanemail", "password": "password123"}
    response = await client.post(f"{API_PREFIX}/auth/register", json=payload)
    
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

# ============================================================================
# TEST: POST /auth/login
# ============================================================================

async def test_login_success(client, db_session):
    """
    Test login returns access token and correct permissions.
    Target URL: /api/v1/auth/login
    """
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    email = "login@test.com"
    pwd = "password123"
    # Registramos al usuario primero
    await client.post(f"{API_PREFIX}/auth/register", json={"email": email, "password": pwd})

    # OAuth2PasswordRequestForm requiere 'data' (form-url-encoded), no 'json'
    login_data = {"username": email, "password": pwd}
    response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    # Verificamos que devuelva roles y permisos como definiste en tu router
    assert "roles" in data
    assert "permissions" in data
    assert "Reader" in data["roles"]

async def test_login_invalid_credentials(client, db_session):
    """
    Test login fails with incorrect password.
    """
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    email = "wrong@test.com"
    await client.post(f"{API_PREFIX}/auth/register", json={"email": email, "password": "correct_password"})

    login_data = {"username": email, "password": "wrong_password"}
    response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert "incorrect email or password" in response.json()["detail"].lower()

async def test_login_user_not_found(client):
    """Verify login fails when user doesn't exist."""
    login_data = {"username": "nonexistent@test.com", "password": "anypassword"}
    response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

async def test_login_inactive_user(client, db_session):
    """Verify login fails for deactivated users."""
    from app.features.users.models import User
    from sqlalchemy.future import select
    
    # Setup
    role = Role(name=RoleName.READER.value, description="Default role")
    db_session.add(role)
    await db_session.commit()
    
    # Create inactive user
    inactive_user = User(
        email="inactive@test.com",
        hashed_password=get_password_hash("password123"),
        is_active=False
    )
    inactive_user.roles = [role]
    db_session.add(inactive_user)
    await db_session.commit()
    
    # Try to login
    login_data = {"username": "inactive@test.com", "password": "password123"}
    response = await client.post(f"{API_PREFIX}/auth/login", data=login_data)
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

# ============================================================================
# TEST: GET /auth/me
# ============================================================================

async def test_get_current_user_me_success(client, db_session):
    """
    Test that an authenticated user can retrieve their own profile data.
    Flow: Register -> Login -> Fetch /me with JWT Token.
    """
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    email = "me_test@example.com"
    pwd = "password123"
    await client.post(f"{API_PREFIX}/auth/register", json={"email": email, "password": pwd})

    # Get the access token
    login_res = await client.post(f"{API_PREFIX}/auth/login", data={"username": email, "password": pwd})
    token = login_res.json()["access_token"]

    # Request /me with Authorization header
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
    
    assert response.status_code == status.HTTP_200_OK
    assert response.json()["email"] == email

async def test_get_me_unauthorized(client):
    """
    Verify that the /me endpoint rejects requests without a valid token.
    """
    response = await client.get(f"{API_PREFIX}/auth/me")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

async def test_get_me_with_reader_role(client, db_session):
    """Verify /me returns correct permissions for Reader role."""
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    email = "reader@test.com"
    pwd = "password123"
    await client.post(f"{API_PREFIX}/auth/register", json={"email": email, "password": pwd})
    
    login_res = await client.post(f"{API_PREFIX}/auth/login", data={"username": email, "password": pwd})
    token = login_res.json()["access_token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
    
    data = response.json()
    assert RoleName.READER in data["roles"]
    assert "book:read" in data["permissions"]
    assert "comment:create" in data["permissions"]
    assert "club:join" in data["permissions"]
    assert "annotation:create" in data["permissions"]

async def test_get_me_with_admin_role(client, db_session):
    """Verify /me returns wildcard permissions for Admin role."""
    from app.features.users.models import User
    
    reader_role = Role(name=RoleName.READER.value, description="Default role")
    admin_role = Role(name=RoleName.ADMIN.value, description="Admin role")
    db_session.add(reader_role)
    db_session.add(admin_role)
    await db_session.commit()
    
    # Create admin user
    admin_user = User(
        email="admin@test.com",
        hashed_password=get_password_hash("adminpass123"),
        is_active=True
    )
    admin_user.roles = [admin_role]
    db_session.add(admin_user)
    await db_session.commit()
    
    login_res = await client.post(
        f"{API_PREFIX}/auth/login",
        data={"username": "admin@test.com", "password": "adminpass123"}
    )
    token = login_res.json()["access_token"]
    
    headers = {"Authorization": f"Bearer {token}"}
    response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
    
    data = response.json()
    assert "Admin" in data["roles"]
    assert "*" in data["permissions"]

async def test_get_me_invalid_token(client):
    """Verify /me rejects invalid/malformed token."""
    headers = {"Authorization": "Bearer invalid_token"}
    response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

async def test_get_me_expired_token(client, db_session):
    """Verify /me rejects expired token."""
    db_session.add(Role(name=RoleName.READER.value, description="Default role"))
    await db_session.commit()
    
    # Create expired token manually
    expired_token = jwt.encode(
        {
            "sub": "expired@test.com",
            "roles": [RoleName.READER],
            "exp": datetime.now(timezone.utc) - timedelta(hours=1)  # Expired 1 hour ago
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    
    headers = {"Authorization": f"Bearer {expired_token}"}
    response = await client.get(f"{API_PREFIX}/auth/me", headers=headers)
    
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
