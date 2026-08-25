from fastapi import APIRouter
from src.controllers.audit_event_controller import list_audit_event
router = APIRouter(prefix="/api/audit-event", tags=["AuditEvent"])
router.get("")(list_audit_event)
