from src.services.evidence_item_service import EvidenceItemService
service = EvidenceItemService()
def list_evidence_item():
    return service.list()
