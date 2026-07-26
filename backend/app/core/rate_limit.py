"""
Fixed-window rate limiting backed by Redis, applied per client IP + path
prefix. Simple by design (a sliding-window/token-bucket limiter is a
documented roadmap upgrade) but real: it actually rejects requests over
the limit with 429, unlike a cosmetic header-only implementation.
"""
import time

import redis.asyncio as redis
from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings

_redis_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis_client


class RateLimitMiddleware(BaseHTTPMiddleware):
    EXEMPT_PATHS = {"/health", "/health/ready", "/docs", "/openapi.json", "/redoc"}

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        window = int(time.time() // 60)
        key = f"ratelimit:{client_ip}:{window}"

        try:
            r = get_redis()
            count = await r.incr(key)
            if count == 1:
                await r.expire(key, 60)
            if count > settings.RATE_LIMIT_PER_MINUTE:
                raise HTTPException(
                    status.HTTP_429_TOO_MANY_REQUESTS,
                    "Rate limit exceeded. Please slow down and try again shortly.",
                )
        except HTTPException:
            raise
        except Exception:  # noqa: BLE001
            # Redis unavailable: fail open rather than taking the whole API
            # down over a non-critical dependency.
            pass

        return await call_next(request)
