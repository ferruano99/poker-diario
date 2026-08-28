from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.entitlements import FREE_NOTES_CAP, has_feature
from app.models.note import Note, NoteSource, NoteTag
from app.models.user import User


class NotesCapExceeded(Exception):
    """El usuario alcanzó el tope de apuntes de su plan (spec §3, cap free)."""

    def __init__(self, cap: int) -> None:
        self.cap = cap
        super().__init__(f"Límite de {cap} apuntes alcanzado para tu plan")


def _note_cap(user: User) -> int | None:
    """Tope de apuntes del usuario, o None si es ilimitado (feature 'apuntes')."""
    return None if has_feature(user.plan, "apuntes") else FREE_NOTES_CAP


def count_notes(db: Session, user: User) -> int:
    stmt = select(func.count()).select_from(Note).where(Note.user_id == user.id)
    return int(db.scalar(stmt) or 0)


def _ensure_room(db: Session, user: User) -> None:
    cap = _note_cap(user)
    if cap is not None and count_notes(db, user) >= cap:
        raise NotesCapExceeded(cap)


def list_notes(
    db: Session, user: User, *, tag: str | None = None, q: str | None = None
) -> list[Note]:
    """Apuntes del usuario, más recientes primero. Filtra por `tag` y busca `q`."""
    stmt = select(Note).where(Note.user_id == user.id)
    if tag:
        normalized = tag.strip().lower()
        stmt = stmt.where(Note.tags.any(NoteTag.tag == normalized))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            Note.titulo.ilike(pattern) | Note.contenido_md.ilike(pattern)
        )
    stmt = stmt.order_by(Note.updated_at.desc(), Note.id.desc())
    return list(db.scalars(stmt).unique().all())


def get_owned_note(db: Session, user: User, note_id: int) -> Note | None:
    note = db.get(Note, note_id)
    if note is None or note.user_id != user.id:
        return None
    return note


def _set_tags(note: Note, tags: list[str]) -> None:
    note.tags = [NoteTag(tag=t) for t in tags]


def create_note(
    db: Session,
    user: User,
    *,
    titulo: str,
    contenido_md: str,
    tags: list[str],
    source: NoteSource = NoteSource.manual,
    external_ref: str | None = None,
) -> Note:
    _ensure_room(db, user)
    note = Note(
        user_id=user.id,
        titulo=titulo,
        contenido_md=contenido_md,
        source=source,
        external_ref=external_ref,
    )
    _set_tags(note, tags)
    db.add(note)
    db.flush()
    return note


def update_note(
    db: Session,
    note: Note,
    *,
    titulo: str | None = None,
    contenido_md: str | None = None,
    tags: list[str] | None = None,
) -> Note:
    if titulo is not None:
        note.titulo = titulo
    if contenido_md is not None:
        note.contenido_md = contenido_md
    if tags is not None:
        _set_tags(note, tags)
    db.flush()
    return note


def delete_note(db: Session, note: Note) -> None:
    db.delete(note)
    db.flush()
