from src.seed import seed
class AuditEventRepository:
    def find_all(self):
        return seed["auditEvent"]
