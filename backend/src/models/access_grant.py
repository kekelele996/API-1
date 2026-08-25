from pydantic import BaseModel
class AccessGrant(BaseModel):
    id: int | float
    evidence_id: int | float
    grantee_id: int | float
    permission_scope: str
    expires_at: str
    grant_status: str
    granted_by: str
