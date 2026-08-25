from pydantic import BaseModel
class PreservationRecord(BaseModel):
    id: int | float
    evidence_id: int | float
    action_type: str
    operator_id: int | float
    action_at: str
    hash_before: str
    hash_after: str
    note: str
