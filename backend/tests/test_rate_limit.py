import pytest
from fastapi import HTTPException
from redis.exceptions import RedisError
from starlette.requests import Request
from app.core import rate_limit
from app.core.config import Settings


class FakeRedis:
    def __init__(self):
        self.count = 0
        self.failure = False

    def eval(self, _script, _key_count, _key, window_seconds):
        if self.failure:
            raise RedisError("unavailable")
        self.count += 1
        return self.count, window_seconds


def make_request() -> Request:
    return Request({
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/v1/auth/login",
        "raw_path": b"/api/v1/auth/login",
        "query_string": b"",
        "headers": [],
        "client": ("192.0.2.10", 1234),
        "server": ("testserver", 80),
    })


def test_rate_limit_blocks_requests_after_limit(monkeypatch):
    client = FakeRedis()
    monkeypatch.setattr(rate_limit, "_redis", client)
    monkeypatch.setattr(rate_limit, "get_settings", lambda: Settings(rate_limit_enabled=True))

    rate_limit.enforce_rate_limit(make_request(), "login", 2, 60)
    rate_limit.enforce_rate_limit(make_request(), "login", 2, 60)
    with pytest.raises(HTTPException) as error:
        rate_limit.enforce_rate_limit(make_request(), "login", 2, 60)
    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "60"


def test_rate_limit_fails_closed_when_redis_is_unavailable(monkeypatch):
    client = FakeRedis()
    client.failure = True
    monkeypatch.setattr(rate_limit, "_redis", client)
    monkeypatch.setattr(rate_limit, "get_settings", lambda: Settings(rate_limit_enabled=True))

    with pytest.raises(HTTPException) as error:
        rate_limit.enforce_rate_limit(make_request(), "login", 10, 60)
    assert error.value.status_code == 503
