from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.export import ExportOut
from app.schemas.settings import UserSettingsIn, UserSettingsOut
from app.services import export as export_svc
from app.services import settings as svc

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/settings", response_model=UserSettingsOut)
def get_settings(user: CurrentUser) -> UserSettingsOut:
    return svc.read_settings(user)


@router.get("/export", response_model=ExportOut)
def get_export(user: CurrentUser, db: DbSession) -> ExportOut:
    """Backup completo del usuario (§10 exportData del legacy). Sin
    `require_feature`: exportar tus propios datos no es una feature de plan."""
    return export_svc.build_export(db, user)


@router.put("/settings", response_model=UserSettingsOut)
def put_settings(data: UserSettingsIn, user: CurrentUser, db: DbSession) -> UserSettingsOut:
    """Merge de ajustes: solo se aplican las claves enviadas.

    Sin `require_feature`: los ajustes de la cuenta (modo oscuro) no son una
    feature de producto, los tiene cualquier plan.
    """
    result = svc.merge_settings(db, user, data)
    db.commit()
    return result
