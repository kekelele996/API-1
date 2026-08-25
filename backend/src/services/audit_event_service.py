from src.repositories.audit_event_repository import AuditEventRepository
class AuditEventService:
    def __init__(self):
        self.repo = AuditEventRepository()
    def list(self):
        return self.repo.find_all()
