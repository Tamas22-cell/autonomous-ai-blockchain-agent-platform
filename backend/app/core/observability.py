import json
import logging
import time
import uuid

from fastapi import Request
from sqlalchemy import text

from backend.app.core.database import engine
from backend.app.core.redis import redis_client

logger = logging.getLogger("agent_platform")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
logger.setLevel(logging.INFO)


def readiness_status() -> dict:
    services = {
        "database": False,
        "redis": False,
    }

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        services["database"] = True
    except Exception:
        pass

    try:
        services["redis"] = bool(redis_client.ping())
    except Exception:
        pass

    return {
        "status": "ready" if all(services.values()) else "degraded",
        "services": services,
    }


async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    started = time.perf_counter()

    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except Exception:
        status_code = 500
        raise
    finally:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                },
                separators=(",", ":"),
            )
        )
