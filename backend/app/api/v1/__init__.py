from fastapi import APIRouter

from app.api.v1 import (
    admin,
    auth,
    dashboard,
    direction,
    health,
    me,
    mejoras,
    months,
    motivational,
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
