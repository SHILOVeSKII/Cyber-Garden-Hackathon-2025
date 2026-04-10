"""
Tests for security utilities (password hashing, JWT tokens).
"""
import pytest
from datetime import timedelta

from backend.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


class TestPasswordHashing:
    """Tests for password hashing and verification."""
    
    def test_password_hash_creates_hash(self):
        """Test that password hash creates a different string."""
        password = "mysecretpassword"
        hashed = get_password_hash(password)
        
        assert hashed != password
        assert len(hashed) > 0
    
    def test_password_hash_different_each_time(self):
        """Test that hashing same password gives different results (salt)."""
        password = "mysecretpassword"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        
        assert hash1 != hash2
    
    def test_verify_password_correct(self):
        """Test verifying correct password."""
        password = "mysecretpassword"
        hashed = get_password_hash(password)
        
        assert verify_password(password, hashed) is True
    
    def test_verify_password_incorrect(self):
        """Test verifying incorrect password."""
        password = "mysecretpassword"
        hashed = get_password_hash(password)
        
        assert verify_password("wrongpassword", hashed) is False
    
    def test_verify_password_empty(self):
        """Test verifying with empty password."""
        password = "mysecretpassword"
        hashed = get_password_hash(password)
        
        assert verify_password("", hashed) is False


class TestAccessToken:
    """Tests for access token creation and decoding."""
    
    def test_create_access_token(self):
        """Test creating access token."""
        data = {"sub": "123", "username": "testuser"}
        token = create_access_token(data)
        
        assert token is not None
        assert len(token) > 0
        assert "." in token  # JWT format: header.payload.signature
    
    def test_create_access_token_with_expiry(self):
        """Test creating access token with custom expiry."""
        data = {"sub": "123"}
        token = create_access_token(data, expires_delta=timedelta(hours=1))
        
        assert token is not None
    
    def test_decode_access_token(self):
        """Test decoding valid access token."""
        data = {"sub": "123", "username": "testuser"}
        token = create_access_token(data)
        
        payload = decode_token(token)
        
        assert payload is not None
        assert payload["sub"] == "123"
        assert payload["username"] == "testuser"
        assert payload["type"] == "access"
        assert "exp" in payload
    
    def test_access_token_type(self):
        """Test that access token has correct type."""
        data = {"sub": "123"}
        token = create_access_token(data)
        payload = decode_token(token)
        
        assert payload["type"] == "access"


class TestRefreshToken:
    """Tests for refresh token creation and decoding."""
    
    def test_create_refresh_token(self):
        """Test creating refresh token."""
        data = {"sub": "123"}
        token = create_refresh_token(data)
        
        assert token is not None
        assert len(token) > 0
    
    def test_create_refresh_token_with_expiry(self):
        """Test creating refresh token with custom expiry."""
        data = {"sub": "123"}
        token = create_refresh_token(data, expires_delta=timedelta(days=30))
        
        assert token is not None
    
    def test_decode_refresh_token(self):
        """Test decoding valid refresh token."""
        data = {"sub": "456"}
        token = create_refresh_token(data)
        
        payload = decode_token(token)
        
        assert payload is not None
        assert payload["sub"] == "456"
        assert payload["type"] == "refresh"
        assert "exp" in payload
    
    def test_refresh_token_type(self):
        """Test that refresh token has correct type."""
        data = {"sub": "123"}
        token = create_refresh_token(data)
        payload = decode_token(token)
        
        assert payload["type"] == "refresh"


class TestDecodeToken:
    """Tests for token decoding edge cases."""
    
    def test_decode_invalid_token(self):
        """Test decoding invalid token returns None."""
        result = decode_token("invalid.token.here")
        
        assert result is None
    
    def test_decode_malformed_token(self):
        """Test decoding malformed token returns None."""
        result = decode_token("not-a-jwt")
        
        assert result is None
    
    def test_decode_empty_token(self):
        """Test decoding empty token returns None."""
        result = decode_token("")
        
        assert result is None
    
    def test_decode_token_wrong_signature(self):
        """Test decoding token with wrong signature returns None."""
        # Create a valid token, then modify the signature
        data = {"sub": "123"}
        token = create_access_token(data)
        
        # Modify the last character of the signature
        parts = token.rsplit(".", 1)
        modified_token = parts[0] + ".invalidsignature"
        
        result = decode_token(modified_token)
        assert result is None
