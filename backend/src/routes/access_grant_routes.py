from fastapi import APIRouter
from src.controllers.access_grant_controller import list_access_grant
router = APIRouter(prefix="/api/access-grant", tags=["AccessGrant"])
router.get("")(list_access_grant)
