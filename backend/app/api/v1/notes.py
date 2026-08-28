from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, UploadFile, status

from app.api.deps import DbSession, require_any_feature, require_feature
from app.models.note import Note, NoteSource
from app.models.user import User
from app.schemas.note import (
    ImportConfirmIn,
    ImportPreviewNote,
    ImportPreviewOut,
    NoteIn,
    NoteOut,
    NotePatch,
)
from app.services import note as svc
from app.services import notes_docx
from app.services.note import NotesCapExceeded

router = APIRouter(tags=["notes"])

# CRUD de apuntes: cualquier plan con capacidad de apuntes (free incluido).
NotesUser = Annotated[User, Depends(require_any_feature("apuntes", "apuntes_basico"))]
# Exportar a Word: solo planes con "apuntes" (basic/full), no el free.
ExportUser = Annotated[User, Depends(require_feature("apuntes"))]
# Importar Word: solo "import_docx" (full).
ImportUser = Annotated[User, Depends(require_feature("import_docx"))]

_NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontrado")
_DOCX_MEDIA = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _cap_error(exc: NotesCapExceeded) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
    )


def _content_disposition(filename: str) -> dict[str, str]:
    safe = "".join(c if c.isalnum() or c in " -_." else "_" for c in filename).strip()
    return {"Content-Disposition": f'attachment; filename="{safe or "apunte"}.docx"'}


# ── CRUD ─────────────────────────────────────────────────────────────────────


@router.get("/notes", response_model=list[NoteOut])
def get_notes(
    user: NotesUser,
    db: DbSession,
    tag: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
) -> list[Note]:
    return svc.list_notes(db, user, tag=tag, q=q)


@router.post("/notes", response_model=NoteOut, status_code=status.HTTP_201_CREATED)
def post_note(data: NoteIn, user: NotesUser, db: DbSession) -> Note:
    try:
        note = svc.create_note(
            db, user, titulo=data.titulo, contenido_md=data.contenido_md, tags=data.tags
        )
    except NotesCapExceeded as exc:
        raise _cap_error(exc) from exc
    db.commit()
    return note


@router.get("/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int, user: NotesUser, db: DbSession) -> Note:
    note = svc.get_owned_note(db, user, note_id)
    if note is None:
        raise _NOT_FOUND
    return note


@router.patch("/notes/{note_id}", response_model=NoteOut)
def patch_note(note_id: int, data: NotePatch, user: NotesUser, db: DbSession) -> Note:
    note = svc.get_owned_note(db, user, note_id)
    if note is None:
        raise _NOT_FOUND
    svc.update_note(
        db, note, titulo=data.titulo, contenido_md=data.contenido_md, tags=data.tags
    )
    db.commit()
    return note


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(note_id: int, user: NotesUser, db: DbSession) -> None:
    note = svc.get_owned_note(db, user, note_id)
    if note is None:
        raise _NOT_FOUND
    svc.delete_note(db, note)
    db.commit()


# ── Import Word (previsualización + confirmación) ─────────────────────────────


@router.post("/notes/import/docx", response_model=ImportPreviewOut)
async def import_docx_preview(user: ImportUser, file: UploadFile) -> ImportPreviewOut:
    data = await file.read()
    if len(data) > notes_docx.MAX_DOCX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="El archivo supera el límite de 10 MB",
        )
    fallback = (file.filename or "Apunte").rsplit(".", 1)[0] or "Apunte"
    try:
        parsed, warnings = notes_docx.parse_docx(data, fallback_title=fallback)
    except Exception as exc:  # noqa: BLE001 — cualquier fallo = no es un .docx válido
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo no es un .docx válido",
        ) from exc
    return ImportPreviewOut(
        notes=[
            ImportPreviewNote(titulo=p.titulo, contenido_md=p.contenido_md, tags=p.tags)
            for p in parsed
        ],
        warnings=warnings,
    )


@router.post(
    "/notes/import/docx/confirm",
    response_model=list[NoteOut],
    status_code=status.HTTP_201_CREATED,
)
def import_docx_confirm(data: ImportConfirmIn, user: ImportUser, db: DbSession) -> list[Note]:
    created: list[Note] = []
    try:
        for item in data.notes:
            created.append(
                svc.create_note(
                    db,
                    user,
                    titulo=item.titulo,
                    contenido_md=item.contenido_md,
                    tags=item.tags,
                    source=NoteSource.docx_import,
                )
            )
    except NotesCapExceeded as exc:
        raise _cap_error(exc) from exc
    db.commit()
    return created


# ── Export Word ──────────────────────────────────────────────────────────────


@router.get("/notes/{note_id}/export/docx")
def export_note_docx(note_id: int, user: ExportUser, db: DbSession) -> Response:
    note = svc.get_owned_note(db, user, note_id)
    if note is None:
        raise _NOT_FOUND
    data = notes_docx.note_to_docx(note.titulo, note.contenido_md)
    return Response(
        content=data, media_type=_DOCX_MEDIA, headers=_content_disposition(note.titulo)
    )


@router.get("/notes/export/docx")
def export_notes_docx(
    user: ExportUser,
    db: DbSession,
    tag: Annotated[str | None, Query()] = None,
    ids: Annotated[str | None, Query()] = None,
) -> Response:
    if ids:
        wanted = [int(x) for x in ids.split(",") if x.strip().isdigit()]
        notes = [n for n in (svc.get_owned_note(db, user, i) for i in wanted) if n]
    else:
        notes = svc.list_notes(db, user, tag=tag)
    if not notes:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="No hay apuntes que exportar"
        )
    data = notes_docx.notes_to_docx([(n.titulo, n.contenido_md) for n in notes])
    filename = f"apuntes-{tag}" if tag else "apuntes"
    return Response(
        content=data, media_type=_DOCX_MEDIA, headers=_content_disposition(filename)
    )
