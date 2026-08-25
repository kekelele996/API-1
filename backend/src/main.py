from fastapi import FastAPI
from src.middlewares.auth_middleware import auth_middleware
from src.middlewares.audit_log_middleware import audit_log_middleware
from src.routes.evidence_item_routes import router as evidence_item_router
from src.routes.preservation_record_routes import router as preservation_record_router
from src.routes.custody_transfer_routes import router as custody_transfer_router
from src.routes.access_grant_routes import router as access_grant_router
from src.routes.audit_event_routes import router as audit_event_router

app = FastAPI(title="电子证据链保全 API 服务")
app.middleware("http")(auth_middleware)
app.middleware("http")(audit_log_middleware)

@app.get("/health")
def health():
    return {"status": "ok", "service": "evidence-chain"}

app.include_router(evidence_item_router)
app.include_router(preservation_record_router)
app.include_router(custody_transfer_router)
app.include_router(access_grant_router)
app.include_router(audit_event_router)
