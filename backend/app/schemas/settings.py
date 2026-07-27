from pydantic import BaseModel, Field


class UserSettingsIn(BaseModel):
    """Ajustes editables por el usuario. Solo se aplican las claves enviadas.

    `users.settings` guarda además claves que escribe el servidor (`streak`,
    `last_streak`); por eso esto es un merge y no un reemplazo, y por eso esas
    claves no aparecen aquí: no son escribibles desde la API.
    """

    dark_mode: bool | None = None
    dir_porque: str | None = Field(default=None, max_length=5000)
    dismissed_month_alerts: list[str] | None = None


class UserSettingsOut(BaseModel):
    """Ajustes tal y como los lee el frontend (con sus defaults)."""

    dark_mode: bool = False
    dir_porque: str = ""
    dismissed_month_alerts: list[str] = []
