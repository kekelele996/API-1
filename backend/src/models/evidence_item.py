from pydantic import BaseModel
class EvidenceItem(BaseModel):
    id: int | float
    evidence_no: str
    title: str
    evidence_type: str
    source_desc: str
    file_path: str
    sha256_hash: str
    owner_id: int | float
    status: str
