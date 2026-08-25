from fastapi import APIRouter
from src.controllers.custody_transfer_controller import list_custody_transfer
router = APIRouter(prefix="/api/custody-transfer", tags=["CustodyTransfer"])
router.get("")(list_custody_transfer)
