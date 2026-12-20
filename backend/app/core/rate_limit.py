import logging
from fastapi import HTTPException, Request
from redis import Redis
from redis.exceptions import RedisError
from app.core.config import get_settings

logger = logging.getLogger(__name__)
_redis: Redis | None = None

_INCREMENT_WITH_EXPIRY = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return {count, redis.call('TTL', KEYS[1])}
"""


def _client() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(
            get_settings().redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
    return _redis


def enforce_rate_limit(request: Request, bucket: str, limit: int, window_seconds: int) -> None:
    if not get_settings().rate_limit_enabled:
        return
    client_ip = request.client.host if request.client else "unknown"
    key = f"linguamind:rate:{bucket}:{client_ip}"
    try:
        count, ttl = _client().eval(_INCREMENT_WITH_EXPIRY, 1, key, window_seconds)
    except RedisError as exc:
        logger.exception("Rate-limit store unavailable")
        raise HTTPException(status_code=503, detail="Request protection is temporarily unavailable") from exc
    if int(count) > limit:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(max(1, int(ttl)))},
        )
