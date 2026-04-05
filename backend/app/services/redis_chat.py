import json
from typing import Any

import redis

from app.config import settings

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(settings.redis_url, decode_responses=True)
    return _client


def redis_key_history(conv_id: int) -> str:
    return f"chat:history:{conv_id}"


def append_message(conv_id: int, role: str, content: str, max_messages: int = 40) -> None:
    r = get_redis()
    key = redis_key_history(conv_id)
    item = json.dumps({"role": role, "content": content}, ensure_ascii=False)
    r.rpush(key, item)
    r.ltrim(key, -max_messages, -1)
    r.expire(key, 86400 * 7)


def get_history(conv_id: int) -> list[dict[str, Any]]:
    r = get_redis()
    key = redis_key_history(conv_id)
    raw = r.lrange(key, 0, -1)
    out: list[dict[str, Any]] = []
    for x in raw:
        try:
            out.append(json.loads(x))
        except json.JSONDecodeError:
            continue
    return out


def clear_history(conv_id: int) -> None:
    get_redis().delete(redis_key_history(conv_id))
