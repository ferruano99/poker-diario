from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.motivational import MotivationalPhrase
from app.models.user import User


def list_phrases(db: Session, user: User) -> list[MotivationalPhrase]:
    """Frases del usuario en orden de creación (como el array del legacy)."""
    return list(
        db.scalars(
            select(MotivationalPhrase)
            .where(MotivationalPhrase.user_id == user.id)
            .order_by(MotivationalPhrase.id)
        ).all()
    )


def add_phrase(db: Session, user: User, texto: str) -> MotivationalPhrase:
    phrase = MotivationalPhrase(user_id=user.id, frase=texto)
    db.add(phrase)
    db.flush()
    return phrase


def get_owned_phrase(db: Session, user: User, phrase_id: int) -> MotivationalPhrase | None:
    phrase = db.get(MotivationalPhrase, phrase_id)
    if phrase is None or phrase.user_id != user.id:
        return None
    return phrase


def delete_phrase(db: Session, phrase: MotivationalPhrase) -> None:
    db.delete(phrase)
    db.flush()
