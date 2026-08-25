from src.seed import seed
class EvidenceItemRepository:
    def find_all(self):
        return seed["evidenceItem"]
