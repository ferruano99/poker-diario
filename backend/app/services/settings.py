from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.settings import UserSettingsIn, UserSettingsOut


def read_settings(user: User) -> UserSettingsOut:
    """Lee los ajustes del usuario aplicando defaults a lo que falte."""
    return UserSettingsOut.model_validate(
        {k: v for k, v in user.settings.items() if k in UserSettingsOut.model_fields}
    )


def merge_settings(db: Session, user: User, data: UserSettingsIn) -> UserSettingsOut:
    """Aplica solo las claves enviadas y deja intactas las demás.

    Es un merge, no un reemplazo: `settings` comparte columna con `streak` y
    `last_streak`, que escribe el servidor al guardar un warmup. Reasigna el
    dict entero para que SQLAlchemy vea el cambio en la columna JSONB.
    """
    settings = dict(user.settings)
    settings.update(data.model_dump(exclude_unset=True, exclude_none=True))
    user.settings = settings
    db.flush()
    return read_settings(user)
