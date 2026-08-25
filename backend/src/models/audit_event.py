from pydantic import BaseModel
class AuditEvent(BaseModel):
    id: int | float
    actor_id: int | float
    entity_type: str
    entity_id: int | float
    event_type: str
    ip_address: str
    user_agent: str
    created_at: str
