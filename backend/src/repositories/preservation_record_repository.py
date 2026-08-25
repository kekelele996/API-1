from src.seed import seed
class PreservationRecordRepository:
    def find_all(self):
        return seed["preservationRecord"]
