import enum

from sqlalchemy import Enum
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base declarativa común a todos los modelos (SQLAlchemy 2.0)."""


def pg_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    """Enum nativo de Postgres cuyos valores almacenados son los strings del enum."""
    return Enum(
        enum_cls,
        name=name,
        values_callable=lambda e: [member.value for member in e],
    )
