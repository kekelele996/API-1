from src.repositories.preservation_record_repository import PreservationRecordRepository
class PreservationRecordService:
    def __init__(self):
        self.repo = PreservationRecordRepository()
    def list(self):
        return self.repo.find_all()
