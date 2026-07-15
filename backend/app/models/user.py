import enum
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, pg_enum


class Plan(enum.StrEnum):
    free = "free"
    basic = "basic"
    full = "full"


class Role(enum.StrEnum):
    user = "user"
    admin = "admin"


class AuthProvider(enum.StrEnum):
    password = "password"
    google = "google"
    github = "github"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    # Nullable: costura SSO (un usuario puede autenticarse solo por OAuth).
    password_hash: Mapped[str | None] = mapped_column(String(255), default=None)
    plan: Mapped[Plan] = mapped_column(pg_enum(Plan, "plan"), default=Plan.free)
    role: Mapped[Role] = mapped_column(pg_enum(Role, "role"), default=Role.user)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    identities: Mapped[list["AuthIdentity"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def streak(self) -> int:
        """Racha de días consecutivos con warmup guardado (spec §4: en settings)."""
        return int(self.settings.get("streak", 0))


class AuthIdentity(Base):
    __tablename__ = "auth_identities"
    __table_args__ = (
        UniqueConstraint("provider", "provider_user_id", name="uq_provider_user"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[AuthProvider] = mapped_column(pg_enum(AuthProvider, "auth_provider"))
    provider_user_id: Mapped[str] = mapped_column(String(320))

    user: Mapped[User] = relationship(back_populates="identities")
