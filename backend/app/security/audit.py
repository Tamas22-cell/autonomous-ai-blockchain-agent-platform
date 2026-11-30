import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from backend.app.core.database import SessionLocal
from backend.app.models.audit_event import AuditEvent

LOG_DIR = Path(__file__).resolve().parents[3] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

AUDIT_FILE = LOG_DIR / "audit.jsonl"
GENESIS_HASH = "0" * 64
_audit_lock = Lock()


def _get_last_hash() -> str:
    if not AUDIT_FILE.exists():
        return GENESIS_HASH

    with AUDIT_FILE.open("r", encoding="utf-8") as file:
        lines = [line.strip() for line in file if line.strip()]

    if not lines:
        return GENESIS_HASH

    last_entry = json.loads(lines[-1])

    return last_entry.get("entry_hash", GENESIS_HASH)


def _persist_to_database(event: dict) -> None:
    session = SessionLocal()

    try:
        row = AuditEvent(
            event_id=event["event_id"],
            timestamp=datetime.fromisoformat(event["timestamp"]),
            action=event["action"],
            allowed=event["allowed"],
            reason=event["reason"],
            previous_hash=event["previous_hash"],
            entry_hash=event["entry_hash"],
        )

        session.add(row)
        session.commit()

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


def audit_event(action: str, allowed: bool, reason: str) -> dict:
    with _audit_lock:
        previous_hash = _get_last_hash()

        event = {
            "event_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "allowed": allowed,
            "reason": reason,
            "previous_hash": previous_hash,
        }

        canonical = json.dumps(
            event,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        entry_hash = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

        event["entry_hash"] = entry_hash

        with AUDIT_FILE.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(
                    event,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                + "\n"
            )
            file.flush()

        _persist_to_database(event)

        return event


def verify_audit_chain() -> dict:
    if not AUDIT_FILE.exists():
        return {
            "valid": True,
            "entries": 0,
            "message": "Audit log does not exist yet",
        }

    with AUDIT_FILE.open("r", encoding="utf-8") as file:
        lines = [line.strip() for line in file if line.strip()]

    previous_hash = GENESIS_HASH

    for index, line in enumerate(lines, start=1):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return {
                "valid": False,
                "line": index,
                "message": "Invalid JSON",
            }

        stored_hash = event.get("entry_hash")

        if not stored_hash:
            return {
                "valid": False,
                "line": index,
                "message": "Missing entry_hash",
            }

        if event.get("previous_hash") != previous_hash:
            return {
                "valid": False,
                "line": index,
                "message": "Broken hash chain",
            }

        event_without_hash = dict(event)
        event_without_hash.pop("entry_hash", None)

        canonical = json.dumps(
            event_without_hash,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

        calculated_hash = hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

        if calculated_hash != stored_hash:
            return {
                "valid": False,
                "line": index,
                "message": "Hash mismatch",
            }

        previous_hash = stored_hash

    return {
        "valid": True,
        "entries": len(lines),
        "message": "Audit chain verified",
    }
