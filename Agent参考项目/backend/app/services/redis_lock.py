import secrets
from redis import Redis
from app.core.config import settings

client = Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=2)
_RELEASE = "if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end"

def acquire_conversation_lock(conversation_id: str, ttl_seconds: int = 180) -> str | None:
    token = secrets.token_urlsafe(24)
    ok = client.set(f"agent:lock:{conversation_id}", token, nx=True, ex=ttl_seconds)
    return token if ok else None

def release_conversation_lock(conversation_id: str, token: str) -> None:
    client.eval(_RELEASE, 1, f"agent:lock:{conversation_id}", token)
