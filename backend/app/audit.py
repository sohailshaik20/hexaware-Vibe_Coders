from fastapi import Request
from sqlalchemy.orm import Session

from .models import AuditLog


def audit(
    db: Session,
    action: str,
    user_id: int | None = None,
    session_id: int | None = None,
    details: dict | None = None,
    request: Request | None = None,
    commit: bool = False,
) -> None:
    ip = ""
    if request is not None and request.client is not None:
        ip = request.client.host or ""
    db.add(AuditLog(user_id=user_id, session_id=session_id, action=action, details=details or {}, ip_address=ip))
    if commit:
        db.commit()
