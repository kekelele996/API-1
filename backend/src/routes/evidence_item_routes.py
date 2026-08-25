from fastapi import APIRouter
from src.controllers.evidence_item_controller import list_evidence_item
router = APIRouter(prefix="/api/evidence-item", tags=["EvidenceItem"])
router.get("")(list_evidence_item)
