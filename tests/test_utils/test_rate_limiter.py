"""
Tests for rate limiter utility.
"""
import pytest
import asyncio

from backend.infrastructure.rate_limiter.sliding_window import SlidingWindowRateLimiter


pytestmark = pytest.mark.asyncio


class TestSlidingWindowRateLimiter:
    """Tests for SlidingWindowRateLimiter class."""
    
    async def test_acquire_under_limit(self):
        """Test acquire returns True when under limit."""
        limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=1.0)
        
        result = await limiter.acquire("client1")
        
        assert result is True
    
    async def test_acquire_multiple_under_limit(self):
        """Test multiple acquires under limit all succeed."""
        limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=1.0)
        
        results = []
        for _ in range(5):
            results.append(await limiter.acquire("client1"))
        
        assert all(results)
    
    async def test_acquire_over_limit(self):
        """Test acquire returns False when over limit."""
        limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=1.0)
        
        # Use up all requests
        for _ in range(3):
            await limiter.acquire("client1")
        
        # This should fail
        result = await limiter.acquire("client1")
        
        assert result is False
    
    async def test_acquire_different_clients_independent(self):
        """Test that different clients have independent limits."""
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=1.0)
        
        # Client 1 uses up their limit
        await limiter.acquire("client1")
        await limiter.acquire("client1")
        client1_third = await limiter.acquire("client1")
        
        # Client 2 should still be able to acquire
        client2_first = await limiter.acquire("client2")
        
        assert client1_third is False
        assert client2_first is True
    
    async def test_acquire_after_window_expires(self):
        """Test that requests are allowed after window expires."""
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=0.1)
        
        # Use up limit
        await limiter.acquire("client1")
        await limiter.acquire("client1")
        
        # Wait for window to expire
        await asyncio.sleep(0.15)
        
        # Should be allowed now
        result = await limiter.acquire("client1")
        
        assert result is True
    
    async def test_wait_and_acquire(self):
        """Test wait_and_acquire waits and then succeeds."""
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=0.1)
        
        # Use up limit
        await limiter.acquire("client1")
        await limiter.acquire("client1")
        
        # This should wait and then succeed
        await limiter.wait_and_acquire("client1")
        
        # If we get here without timeout, test passes
        assert True
    
    async def test_get_remaining_requests(self):
        """Test get_remaining_requests returns correct count."""
        limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=1.0)
        
        assert limiter.get_remaining_requests("client1") == 5
        
        await limiter.acquire("client1")
        assert limiter.get_remaining_requests("client1") == 4
        
        await limiter.acquire("client1")
        await limiter.acquire("client1")
        assert limiter.get_remaining_requests("client1") == 2
    
    async def test_get_remaining_requests_unknown_client(self):
        """Test get_remaining_requests for unknown client returns max."""
        limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=1.0)
        
        assert limiter.get_remaining_requests("unknown_client") == 10
    
    async def test_sliding_window_cleanup(self):
        """Test that old requests are cleaned up in sliding window."""
        limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=0.1)
        
        # Make 2 requests
        await limiter.acquire("client1")
        await limiter.acquire("client1")
        
        # Wait for window to expire
        await asyncio.sleep(0.15)
        
        # Make 2 more requests (old ones should be cleaned up)
        result1 = await limiter.acquire("client1")
        result2 = await limiter.acquire("client1")
        
        assert result1 is True
        assert result2 is True
    
    async def test_concurrent_acquires(self):
        """Test concurrent acquire calls are handled correctly."""
        limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=1.0)
        
        # Make 5 concurrent requests
        tasks = [limiter.acquire("client1") for _ in range(5)]
        results = await asyncio.gather(*tasks)
        
        # All should succeed
        assert all(results)
        
        # 6th should fail
        assert await limiter.acquire("client1") is False
    
    async def test_limiter_initialization(self):
        """Test limiter can be initialized with custom values."""
        limiter = SlidingWindowRateLimiter(max_requests=100, window_seconds=60.0)
        
        assert limiter._max_requests == 100
        assert limiter._window_seconds == 60.0
