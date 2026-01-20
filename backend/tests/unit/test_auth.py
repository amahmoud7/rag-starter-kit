"""
Unit tests for authentication and security.
"""

import pytest
from datetime import timedelta
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_access_token,
    verify_refresh_token,
    TokenExpiredError,
    InvalidTokenError
)


class TestPasswordHashing:
    """Tests for password hashing functions."""
    
    def test_hash_password(self):
        """Test password hashing."""
        password = "securepassword123"
        hashed = hash_password(password)
        
        assert hashed != password
        assert hashed.startswith("$2b$")
    
    def test_verify_password_correct(self):
        """Test password verification with correct password."""
        password = "securepassword123"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True
    
    def test_verify_password_incorrect(self):
        """Test password verification with incorrect password."""
        password = "securepassword123"
        hashed = hash_password(password)
        
        assert verify_password("wrongpassword", hashed) is False


class TestJWTTokens:
    """Tests for JWT token functions."""
    
    def test_create_access_token(self):
        """Test access token creation."""
        data = {"sub": "user-123", "email": "test@example.com"}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_create_refresh_token(self):
        """Test refresh token creation."""
        data = {"sub": "user-123"}
        token = create_refresh_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_decode_valid_token(self):
        """Test decoding a valid token."""
        data = {"sub": "user-123", "email": "test@example.com"}
        token = create_access_token(data)
        
        payload = decode_token(token)
        
        assert payload["sub"] == "user-123"
        assert payload["email"] == "test@example.com"
        assert payload["type"] == "access"
    
    def test_verify_access_token(self):
        """Test access token verification."""
        data = {"sub": "user-123"}
        token = create_access_token(data)
        
        payload = verify_access_token(token)
        
        assert payload["sub"] == "user-123"
        assert payload["type"] == "access"
    
    def test_verify_refresh_token(self):
        """Test refresh token verification."""
        data = {"sub": "user-123"}
        token = create_refresh_token(data)
        
        payload = verify_refresh_token(token)
        
        assert payload["sub"] == "user-123"
        assert payload["type"] == "refresh"
    
    def test_access_token_as_refresh_fails(self):
        """Test that access token fails refresh verification."""
        data = {"sub": "user-123"}
        token = create_access_token(data)
        
        with pytest.raises(InvalidTokenError):
            verify_refresh_token(token)
    
    def test_refresh_token_as_access_fails(self):
        """Test that refresh token fails access verification."""
        data = {"sub": "user-123"}
        token = create_refresh_token(data)
        
        with pytest.raises(InvalidTokenError):
            verify_access_token(token)
    
    def test_invalid_token_format(self):
        """Test decoding an invalid token."""
        with pytest.raises(InvalidTokenError):
            decode_token("invalid.token.format")
