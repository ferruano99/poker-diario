from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MotivationalPhrase(Base):
    """Frase motivacional del usuario (spec §4).

    Se muestra en Warmup y Dashboard, rotando una por día mediante un hash
    determinista de la fecha — igual que el legacy (hashDate/getActiveFraseIdx).
    """

    __tablename__ = "motivational_phrases"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    frase: Mapped[str] = mapped_column(Text)
