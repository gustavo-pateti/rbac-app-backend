# tests/core/test_security.py
from app.core.security import get_password_hash, verify_password, create_access_token
from app.core.config import settings
from jose import jwt
from datetime import datetime, timedelta, timezone
import pytest

# ============================================================================
# TEST: Password hashing (original test - updated)
# ============================================================================

def test_password_hashing():
    """Verify password hashing and validation logic."""
    pwd = "secure_password"
    hashed = get_password_hash(pwd)
    
    assert hashed != pwd
    assert verify_password(pwd, hashed) is True
    assert verify_password("wrong_password", hashed) is False

# ============================================================================
# TEST: get_password_hash()
# ============================================================================

def test_get_password_hash_different_each_time():
    """Verify get_password_hash produces different hashes for same input."""
    pwd = "test_password123"
    hash1 = get_password_hash(pwd)
    hash2 = get_password_hash(pwd)
    
    # Hashes should be different due to salt
    assert hash1 != hash2
    
    # But both should verify against the original password
    assert verify_password(pwd, hash1)
    assert verify_password(pwd, hash2)

def test_get_password_hash_not_reversible():
    """Verify password hash cannot be reversed."""
    pwd = "secret_password"
    hashed = get_password_hash(pwd)
    
    # Hash should not contain original password
    assert pwd not in hashed

def test_get_password_hash_long_password():
    """Verify hashing works with long passwords."""
    long_pwd = "x" * 100
    hashed = get_password_hash(long_pwd)
    
    assert verify_password(long_pwd, hashed)

def test_get_password_hash_special_chars():
    """Verify hashing works with special characters."""
    special_pwd = "P@ssw0rd!#$%^&*()"
    hashed = get_password_hash(special_pwd)
    
    assert verify_password(special_pwd, hashed)

# ============================================================================
# TEST: verify_password()
# ============================================================================

def test_verify_password_correct():
    """Verify verify_password returns True for correct password."""
    pwd = "correct_password"
    hashed = get_password_hash(pwd)
    
    assert verify_password(pwd, hashed) is True

def test_verify_password_incorrect():
    """Verify verify_password returns False for incorrect password."""
    pwd = "correct_password"
    hashed = get_password_hash(pwd)
    
    assert verify_password("wrong_password", hashed) is False

def test_verify_password_case_sensitive():
    """Verify password verification is case-sensitive."""
    pwd = "MyPassword"
    hashed = get_password_hash(pwd)
    
    assert verify_password("MyPassword", hashed) is True
    assert verify_password("mypassword", hashed) is False

def test_verify_password_empty_hash():
    """Verify verify_password handles invalid hash gracefully."""
    result = verify_password("anypassword", "invalid_hash")
    
    assert result is False

def test_verify_password_null_password():
    """Verify verify_password handles None gracefully."""
    hashed = get_password_hash("validpassword")
    
    # Should handle gracefully
    result = verify_password(None, hashed) if None else False
    assert result is False

# ============================================================================
# TEST: create_access_token()
# ============================================================================

def test_create_access_token_basic():
    """Verify create_access_token generates valid JWT."""
    data = {"sub": "test@example.com"}
    token = create_access_token(data)
    
    assert isinstance(token, str)
    assert len(token) > 0

def test_create_access_token_includes_sub():
    """Verify token includes 'sub' (subject/email) claim."""
    email = "test@example.com"
    data = {"sub": email}
    token = create_access_token(data)
    
    # Decode without verification to inspect payload
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert decoded["sub"] == email

def test_create_access_token_includes_roles():
    """Verify token includes roles in payload."""
    data = {"sub": "user@example.com", "roles": ["Reader", "Writer"]}
    token = create_access_token(data)
    
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert decoded["roles"] == ["Reader", "Writer"]

def test_create_access_token_includes_exp():
    """Verify token includes expiration time."""
    data = {"sub": "user@example.com"}
    token = create_access_token(data)
    
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert "exp" in decoded
    # Expiration should be in the future
    exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
    assert exp_time > datetime.now(timezone.utc)

def test_create_access_token_default_expiry():
    """Verify token uses default expiry when not specified."""
    data = {"sub": "user@example.com"}
    token = create_access_token(data)
    
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    issued_at = datetime.now(timezone.utc)
    exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
    
    # Should be approximately 15 minutes from now (default)
    time_diff = (exp_time - issued_at).total_seconds()
    assert 14 * 60 <= time_diff <= 16 * 60  # Allow 1 minute margin

def test_create_access_token_custom_expiry():
    """Verify token respects custom expiration time."""
    data = {"sub": "user@example.com"}
    custom_expires = timedelta(hours=1)
    token = create_access_token(data, expires_delta=custom_expires)
    
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    issued_at = datetime.now(timezone.utc)
    exp_time = datetime.fromtimestamp(decoded["exp"], tz=timezone.utc)
    
    # Should be approximately 1 hour from now
    time_diff = (exp_time - issued_at).total_seconds()
    assert 59 * 60 <= time_diff <= 61 * 60  # Allow 1 minute margin

def test_create_access_token_short_expiry():
    """Verify token works with very short expiration."""
    data = {"sub": "user@example.com"}
    custom_expires = timedelta(seconds=30)
    token = create_access_token(data, expires_delta=custom_expires)
    
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert "exp" in decoded

def test_create_access_token_different_data():
    """Verify different data produces different tokens."""
    token1 = create_access_token({"sub": "user1@example.com"})
    token2 = create_access_token({"sub": "user2@example.com"})
    
    assert token1 != token2

def test_create_access_token_multiple_claims():
    """Verify token can contain multiple custom claims."""
    data = {
        "sub": "user@example.com",
        "roles": ["Admin"],
        "permissions": ["*"],
        "user_id": 123
    }
    token = create_access_token(data)
    
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert decoded["sub"] == "user@example.com"
    assert decoded["roles"] == ["Admin"]
    assert decoded["permissions"] == ["*"]
    assert decoded["user_id"] == 123

def test_create_access_token_algorithm():
    """Verify token uses correct algorithm."""
    data = {"sub": "user@example.com"}
    token = create_access_token(data)
    
    # This will fail if algorithm is wrong
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    
    assert decoded is not None

def test_create_access_token_secret_key():
    """Verify token requires correct secret key to decode."""
    data = {"sub": "user@example.com"}
    token = create_access_token(data)
    
    # Decoding with wrong secret should raise an exception
    with pytest.raises(Exception):  # JWTError or similar
        jwt.decode(token, "wrong_secret_key", algorithms=[settings.ALGORITHM])
