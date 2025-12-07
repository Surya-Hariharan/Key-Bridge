from redis import Redis
from ..config.settings import settings


_redis: Redis | None = None


def get_redis() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.REDIS_URL)
    return _redis
import redis
from ..config.settings import settings

_redis = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

def get_redis():
    return _redis
