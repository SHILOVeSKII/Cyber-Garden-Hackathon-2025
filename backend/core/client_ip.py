"""Utility for extracting client IP address from a request."""
from fastapi import Request


def get_client_ip(request: Request) -> str:
    """
    Get client IP address.

    Checks proxy headers (X-Forwarded-For, X-Real-IP),
    then falls back to request.client.host.
    """
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()

    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip

    if request.client:
        return request.client.host

    return "unknown"
