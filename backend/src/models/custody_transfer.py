from pydantic import BaseModel
class CustodyTransfer(BaseModel):
    id: int | float
    evidence_id: int | float
    from_user_id: int | float
    to_user_id: int | float
    transfer_reason: str
    transfer_status: str
    confirmed_at: str
