"""Gating de features por capacidades, nunca por `user.plan` directamente.

Este es el ÚNICO sitio donde vive el reparto plan→feature. El resto del código
comprueba capacidades vía `require_feature(...)`; el reparto de abajo es
provisional (Stripe/admin lo mutarán) y debe ser trivial de cambiar aquí.
"""

from app.models.user import Plan

PLAN_FEATURES: dict[Plan, set[str]] = {
    Plan.free: {"rutina", "apuntes_basico"},  # límite: FREE_NOTES_CAP apuntes
    Plan.basic: {"rutina", "apuntes", "export_file"},
    Plan.full: {"rutina", "apuntes", "export_file", "export_trello", "import_docx"},
}

# Tope de apuntes para planes sin la feature "apuntes" (hoy solo `free`, que
# tiene "apuntes_basico"). Se comprueba en el servicio vía `has_feature`, nunca
# ramificando por `plan`.
FREE_NOTES_CAP = 20


def features_for_plan(plan: Plan) -> set[str]:
    return PLAN_FEATURES.get(plan, set())


def has_feature(plan: Plan, feature: str) -> bool:
    return feature in features_for_plan(plan)
