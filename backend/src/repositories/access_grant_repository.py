from src.seed import seed
class AccessGrantRepository:
    def find_all(self):
        return seed["accessGrant"]
