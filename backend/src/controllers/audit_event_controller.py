from src.services.audit_event_service import AuditEventService
service = AuditEventService()
def list_audit_event():
    return service.list()
