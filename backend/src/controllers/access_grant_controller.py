from src.services.access_grant_service import AccessGrantService
service = AccessGrantService()
def list_access_grant():
    return service.list()
