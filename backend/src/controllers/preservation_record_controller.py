from src.services.preservation_record_service import PreservationRecordService
service = PreservationRecordService()
def list_preservation_record():
    return service.list()
