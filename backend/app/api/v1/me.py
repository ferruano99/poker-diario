from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.settings import UserSettingsIn, UserSettingsOut
from app.services import settings as svc

router = APIRouter(prefix="/me", tags=["me"])


@router.get("/settings", response_model=UserSettingsOut)
def get_settings(user: CurrentUser) -> UserSettingsOut:
    return svc.read_settings(user)


@router.put("/settings", response_model=UserSettingsOut)
def put_settings(data: UserSettingsIn, user: CurrentUser, db: DbSession) -> UserSettingsOut:
    """Merge de ajustes: solo se aplican las claves enviadas.

    Sin `require_feature`: los ajustes de la cuenta (modo oscuro) no son una
    feature de producto, los tiene cualquier plan.
    """
    result = svc.merge_settings(db, user, data)
    db.commit()
    return result
