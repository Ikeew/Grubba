from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    clients,
    deconsolidation_files,
    deconsolidation_records,
    export_files,
    export_records,
    files,
    import_records,
    notes,
    ports,
    receipts,
    reports,
    users,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(clients.router)
api_router.include_router(ports.router)
api_router.include_router(export_records.router)
api_router.include_router(export_files.router)
api_router.include_router(import_records.router)
api_router.include_router(deconsolidation_records.router)
api_router.include_router(deconsolidation_files.router)
api_router.include_router(files.router)
api_router.include_router(notes.router)
api_router.include_router(receipts.router)
api_router.include_router(reports.router)
