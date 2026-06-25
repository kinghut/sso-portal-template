import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from .config import settings
from .db import AuditEvent

logger = logging.getLogger("portal.audit")


def audit_event(
    db: Session,
    event: str,
    decision: str,
    user: dict | None = None,
    resource: str | None = None,
    details: dict | None = None,
) -> None:
    user = user or {}
    details = details or {}
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "decision": decision,
        "actor_sub": user.get("sub"),
        "actor_email": user.get("email"),
        "resource": resource,
        "details": details,
    }

    db.add(AuditEvent(**{k: v for k, v in record.items() if k != "timestamp"}))
    db.commit()

    logger.info(json.dumps(record, separators=(",", ":")))
    path = Path(settings.audit_log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, separators=(",", ":")) + "\n")
