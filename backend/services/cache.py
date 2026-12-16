"""Optional Redis cache for company analytics."""

from functools import wraps
import hashlib
import json
import logging

import redis

from ..settings import settings

logger = logging.getLogger(__name__)


class CacheService:
    def __init__(self):
        self.client = None

    def connect(self) -> None:
        client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        try:
            client.ping()
        except redis.exceptions.RedisError:
            logger.info("Redis is unavailable. Analytics will query PostgreSQL directly.")
            client.close()
        else:
            self.client = client

    def close(self) -> None:
        if self.client is not None:
            self.client.close()
            self.client = None

    def is_available(self) -> bool:
        return self.client is not None


cache_service = CacheService()


def cache_response(namespace: str, ttl: int = 600):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            client = cache_service.client
            if client is None:
                return func(*args, **kwargs)
            digest = hashlib.sha256(repr((args, sorted(kwargs.items()))).encode()).hexdigest()
            key = f"esg:v2:{namespace}:{digest}"
            try:
                cached = client.get(key)
                if cached is not None:
                    return json.loads(cached)
            except (redis.exceptions.RedisError, ValueError):
                logger.warning("Analytics cache read failed")
            result = func(*args, **kwargs)
            try:
                client.setex(key, ttl, json.dumps(result))
            except redis.exceptions.RedisError:
                logger.warning("Analytics cache write failed")
            return result

        return wrapper

    return decorator
