import logging

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models.user import Plan, Role
from app.services.users import create_user, get_user_by_email

logger = logging.getLogger(__name__)


def seed_first_admin() -> None:
    """Crea el primer admin desde variables de entorno. Idempotente.

    Solo actúa si FIRST_ADMIN_EMAIL y FIRST_ADMIN_PASSWORD están definidos y el
    usuario aún no existe. El primer admin nunca se crea por registro público.
    """
    settings = get_settings()
    email = settings.first_admin_email
    password = settings.first_admin_password
    if not email or not password:
        return

    with SessionLocal() as db:
        if get_user_by_email(db, email) is not None:
            return
        create_user(db, email=email, password=password, plan=Plan.full, role=Role.admin)
        db.commit()
        logger.info("Primer admin sembrado: %s", email)
