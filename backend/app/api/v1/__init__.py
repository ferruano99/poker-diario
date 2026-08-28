from fastapi import APIRouter

from app.api.v1 import (
    admin,
    auth,
    dashboard,
    direction,
    health,
    import_legacy,
    me,
    mejoras,
    months,
    motivational,
    notes,
    routine,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(routine.router)
api_router.include_router(motivational.router)
api_router.include_router(dashboard.router)
api_router.include_router(mejoras.router)
api_router.include_router(months.router)
api_router.include_router(me.router)
api_router.include_router(direction.router)
api_router.include_router(import_legacy.router)
api_router.include_router(notes.router)
