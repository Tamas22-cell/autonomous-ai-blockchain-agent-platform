import os

from dotenv import load_dotenv
from redis import Redis

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6380/0")

redis_client = Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
)


def redis_health() -> dict:
    return {
        "connected": bool(redis_client.ping()),
        "url": REDIS_URL,
    }
