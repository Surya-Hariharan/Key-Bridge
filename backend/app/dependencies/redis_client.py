import redis
from ..config.settings import settings

_redis = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

def get_redis():
    return _redis
