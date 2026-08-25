from src.services.custody_transfer_service import CustodyTransferService
service = CustodyTransferService()
def list_custody_transfer():
    return service.list()
