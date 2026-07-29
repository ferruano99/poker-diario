from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.import_legacy import ImportSummary, LegacyImportIn
from app.services import import_legacy as svc
from app.services.import_legacy import InvalidLegacyDump

router = APIRouter(prefix="/import", tags=["import"])


@router.post("/legacy", response_model=ImportSummary)
def import_legacy(data: LegacyImportIn, user: CurrentUser, db: DbSession) -> ImportSummary:
    """Vuelca el volcado del localStorage legacy al usuario autenticado (spec §11).

    Idempotente: reimportar el mismo volcado no duplica. Sin `require_feature`
    (migrar tus propios datos no es una feature de plan). 422 si `poker_diario_v2`
    falta o no es JSON válido.
    """
    try:
        summary = svc.import_legacy(db, user, data)
    except InvalidLegacyDump as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    db.commit()
    return summary
