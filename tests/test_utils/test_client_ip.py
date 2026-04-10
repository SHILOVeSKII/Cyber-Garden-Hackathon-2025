"""
Tests for client IP extraction utility.
"""
import pytest
from unittest.mock import MagicMock, PropertyMock

from backend.core.client_ip import get_client_ip


class TestGetClientIP:
    """Tests for get_client_ip function."""
    
    def _create_mock_request(
        self,
        x_forwarded_for: str | None = None,
        x_real_ip: str | None = None,
        client_host: str | None = None,
    ) -> MagicMock:
        """Helper to create a mock FastAPI Request object."""
        request = MagicMock()
        
        # Mock headers
        headers = {}
        if x_forwarded_for is not None:
            headers["X-Forwarded-For"] = x_forwarded_for
        if x_real_ip is not None:
            headers["X-Real-IP"] = x_real_ip
        
        request.headers.get = lambda key, default=None: headers.get(key, default)
        
        # Mock client
        if client_host is not None:
            request.client = MagicMock()
            request.client.host = client_host
        else:
            request.client = None
        
        return request
    
    def test_get_ip_from_x_forwarded_for(self):
        """Test extracting IP from X-Forwarded-For header."""
        request = self._create_mock_request(
            x_forwarded_for="192.168.1.100",
            client_host="127.0.0.1"
        )
        
        result = get_client_ip(request)
        
        assert result == "192.168.1.100"
    
    def test_get_ip_from_x_forwarded_for_multiple(self):
        """Test extracting first IP from X-Forwarded-For with multiple IPs."""
        request = self._create_mock_request(
            x_forwarded_for="192.168.1.100, 10.0.0.1, 172.16.0.1",
            client_host="127.0.0.1"
        )
        
        result = get_client_ip(request)
        
        assert result == "192.168.1.100"
    
    def test_get_ip_from_x_forwarded_for_with_spaces(self):
        """Test that leading/trailing spaces are stripped."""
        request = self._create_mock_request(
            x_forwarded_for="  192.168.1.100  , 10.0.0.1",
            client_host="127.0.0.1"
        )
        
        result = get_client_ip(request)
        
        assert result == "192.168.1.100"
    
    def test_get_ip_from_x_real_ip(self):
        """Test extracting IP from X-Real-IP header."""
        request = self._create_mock_request(
            x_real_ip="10.0.0.50",
            client_host="127.0.0.1"
        )
        
        result = get_client_ip(request)
        
        assert result == "10.0.0.50"
    
    def test_x_forwarded_for_priority_over_x_real_ip(self):
        """Test that X-Forwarded-For takes priority over X-Real-IP."""
        request = self._create_mock_request(
            x_forwarded_for="192.168.1.100",
            x_real_ip="10.0.0.50",
            client_host="127.0.0.1"
        )
        
        result = get_client_ip(request)
        
        assert result == "192.168.1.100"
    
    def test_get_ip_from_client_host(self):
        """Test extracting IP from request.client.host."""
        request = self._create_mock_request(client_host="203.0.113.45")
        
        result = get_client_ip(request)
        
        assert result == "203.0.113.45"
    
    def test_get_ip_unknown_fallback(self):
        """Test fallback to 'unknown' when no IP available."""
        request = self._create_mock_request()
        
        result = get_client_ip(request)
        
        assert result == "unknown"
    
    def test_get_ip_ipv6(self):
        """Test with IPv6 address."""
        request = self._create_mock_request(
            x_forwarded_for="2001:db8::1"
        )
        
        result = get_client_ip(request)
        
        assert result == "2001:db8::1"
    
    def test_get_ip_localhost(self):
        """Test with localhost."""
        request = self._create_mock_request(client_host="127.0.0.1")
        
        result = get_client_ip(request)
        
        assert result == "127.0.0.1"
