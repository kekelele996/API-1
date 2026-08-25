from src.repositories.access_grant_repository import AccessGrantRepository
class AccessGrantService:
    def __init__(self):
        self.repo = AccessGrantRepository()
    def list(self):
        return self.repo.find_all()
