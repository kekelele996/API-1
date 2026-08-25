from fastapi import APIRouter
from src.controllers.preservation_record_controller import list_preservation_record
router = APIRouter(prefix="/api/preservation-record", tags=["PreservationRecord"])
router.get("")(list_preservation_record)
