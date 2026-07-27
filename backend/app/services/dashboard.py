import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dashboard import EstudioHoras, Pt4Day
from app.models.user import User

# Réplica del parser de importPT4 del legacy: cada fila trae tres campos
# entrecomillados (fecha, manos, horas) y la fecha viene como YYYY/MM/DD.
_FIELDS_RE = re.compile(r'"([^"]+)","([^"]+)","([^"]+)"')
_DATE_RE = re.compile(r"^\d{4}/\d{2}/\d{2}$")


def parse_pt4_csv(content: str) -> dict[date, tuple[float, int]]:
    """Devuelve {fecha: (horas, manos)} sumando las filas de cada fecha.

    Salta la cabecera (primera línea) y las filas resumen (cuyo primer campo
    no es una fecha, p. ej. "1 Days"). Filas con números inválidos se ignoran.
    """
    totals: dict[date, tuple[float, int]] = {}
    lines = content.splitlines()
    for line in lines[1:]:  # la primera línea es la cabecera
        match = _FIELDS_RE.search(line)
        if match is None:
            continue
        date_fld, hands_fld, hours_fld = match.groups()
        if not _DATE_RE.match(date_fld):
            continue  # fila resumen tipo "1 Days"
        try:
            manos = int(hands_fld.replace(",", ""))
            horas = float(hours_fld)
        except ValueError:
            continue
        fecha = date.fromisoformat(date_fld.replace("/", "-"))
        prev_horas, prev_manos = totals.get(fecha, (0.0, 0))
        totals[fecha] = (prev_horas + horas, prev_manos + manos)
    return totals


def import_pt4(db: Session, user: User, content: str) -> int:
    """Importa el CSV de PT4 (idempotente por archivo). Devuelve nº de días.

    Para cada fecha del CSV, reemplaza los totales de ese día (reimportar el
    mismo archivo no duplica). Los días que no aparecen en el CSV no se tocan.
    """
    totals = parse_pt4_csv(content)
    for fecha, (horas, manos) in totals.items():
        existing = db.scalar(
            select(Pt4Day).where(Pt4Day.user_id == user.id, Pt4Day.fecha == fecha)
        )
        if existing is None:
            db.add(Pt4Day(user_id=user.id, fecha=fecha, horas=horas, manos=manos))
        else:
            existing.horas = horas
            existing.manos = manos
    db.flush()
    return len(totals)


def list_pt4(
    db: Session, user: User, *, date_from: date | None, date_to: date | None
) -> list[Pt4Day]:
    stmt = select(Pt4Day).where(Pt4Day.user_id == user.id)
    if date_from is not None:
        stmt = stmt.where(Pt4Day.fecha >= date_from)
    if date_to is not None:
        stmt = stmt.where(Pt4Day.fecha <= date_to)
    return list(db.scalars(stmt.order_by(Pt4Day.fecha)).all())


def get_pt4_day(db: Session, user: User, fecha: date) -> Pt4Day | None:
    return db.scalar(
        select(Pt4Day).where(Pt4Day.user_id == user.id, Pt4Day.fecha == fecha)
    )


def delete_pt4_day(db: Session, day: Pt4Day) -> None:
    db.delete(day)
    db.flush()


# ── Horas de estudio ──
def list_estudio_horas(
    db: Session, user: User, *, date_from: date | None, date_to: date | None
) -> list[EstudioHoras]:
    """Horas de estudio en un rango — la vista Mes las acumula por mes."""
    stmt = select(EstudioHoras).where(EstudioHoras.user_id == user.id)
    if date_from is not None:
        stmt = stmt.where(EstudioHoras.fecha >= date_from)
    if date_to is not None:
        stmt = stmt.where(EstudioHoras.fecha <= date_to)
    return list(db.scalars(stmt.order_by(EstudioHoras.fecha)).all())


def get_estudio_horas(db: Session, user: User, fecha: date) -> EstudioHoras | None:
    return db.scalar(
        select(EstudioHoras).where(
            EstudioHoras.user_id == user.id, EstudioHoras.fecha == fecha
        )
    )


def put_estudio_horas(
    db: Session, user: User, fecha: date, horas: float | None
) -> EstudioHoras | None:
    """Upsert de horas de estudio; `horas=None` (o negativo) borra la fila.

    Replica saveEstudioHoras del legacy: input vacío/inválido/<0 elimina el dato.
    """
    existing = get_estudio_horas(db, user, fecha)
    if horas is None or horas < 0:
        if existing is not None:
            db.delete(existing)
            db.flush()
        return None
    if existing is None:
        existing = EstudioHoras(user_id=user.id, fecha=fecha, horas=horas)
        db.add(existing)
    else:
        existing.horas = horas
    db.flush()
    return existing
