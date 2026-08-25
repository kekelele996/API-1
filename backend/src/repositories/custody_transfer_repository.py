from src.seed import seed
class CustodyTransferRepository:
    def find_all(self):
        return seed["custodyTransfer"]
