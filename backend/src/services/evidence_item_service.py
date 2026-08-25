from src.repositories.evidence_item_repository import EvidenceItemRepository
class EvidenceItemService:
    def __init__(self):
        self.repo = EvidenceItemRepository()
    def list(self):
        return self.repo.find_all()
