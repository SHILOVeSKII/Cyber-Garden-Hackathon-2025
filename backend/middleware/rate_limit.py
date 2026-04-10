"""Global rate limiting dependency -- applied like JWT auth via Depends().

Usage in routers:
    @router.get("/some_route")
    async def handler(_ip: str = Depends(check_rate_limit)):
        ...

Returns the client IP so the route can use it if needed.
Raises HTTP 429 when the limit is exceeded.
"""
from fastapi import Depends, HTTPException, Request, status

from backend.core.client_ip import get_client_ip
from backend.dependencies import get_rate_limiter
from backend.infrastructure.rate_limiter.interfaces import RateLimiterInterface


async def check_rate_limit(
    request: Request,
    limiter: RateLimiterInterface = Depends(get_rate_limiter),
) -> str:
    """
    Extract client IP, enforce rate limit, return IP.

    Analogous to ``get_current_user`` for JWT -- plug it into any route
    via ``Depends(check_rate_limit)`` and rate limiting is handled
    transparently.
    """
    client_ip = get_client_ip(request)
    allowed = await limiter.acquire(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again later.",
        )
    return client_ip
