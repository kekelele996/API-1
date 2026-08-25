from src.repositories.custody_transfer_repository import CustodyTransferRepository
class CustodyTransferService:
    def __init__(self):
        self.repo = CustodyTransferRepository()
    def list(self):
        return self.repo.find_all()
