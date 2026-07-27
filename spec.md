# SPEC — Poker Diario (v2)

## 1. Visión

Migrar la app "Poker Diario Rutina" (actualmente un único HTML con vanilla JS y localStorage) a una aplicación web multiusuario con backend, base de datos y frontend moderno, unificada en un monorepo de GitHub. Añadir un módulo nuevo: **Apuntes de póker**, con importación y exportación en ambas direcciones tanto de documentos Word como de Trello.

## 2. Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16, Pydantic v2. Gestión de dependencias con `uv`.
- **Frontend:** React 18 + Vite + TypeScript. Estado de servidor con TanStack Query. El diseño visual replica el de `legacy/index.html` (referencia canónica de UX).
- **Auth:** JWT (access + refresh) con contraseñas hasheadas (argon2/bcrypt). Registro + login.
- **Infra local:** docker-compose con 3 servicios (db, backend, frontend). Configuración 100% por variables de entorno (12-factor) para que el despliegue futuro en una plataforma (Railway/Render/Fly) sea trivial.
- **CI:** GitHub Actions — pytest + mypy + ruff en backend; tsc + build en frontend.

## 3. Multiusuario, planes y roles

Todos los datos cuelgan de `user_id`. Ningún endpoint devuelve datos de otro usuario. Los tests deben incluir al menos un test de aislamiento (el usuario B no ve datos del usuario A).

**Dos ejes independientes en `users`:**

- `plan` (enum: `free` | `basic` | `full`, default `free`): controla acceso a funcionalidades del producto.
- `role` (enum: `user` | `admin`, default `user`): controla acceso a operaciones de administración. Un admin puede tener cualquier plan.

**Entitlements (gating de features):** el código nunca comprueba el plan directamente; comprueba capacidades. Un único mapa en `backend/app/core/entitlements.py`:

```python
PLAN_FEATURES = {
    "free":  {"rutina", "apuntes_basico"},          # límite: 20 apuntes
    "basic": {"rutina", "apuntes", "export_file"},
    "full":  {"rutina", "apuntes", "export_file", "export_trello", "import_docx"},
}
```

Dependency de FastAPI `require_feature("import_docx")` aplicada a los endpoints correspondientes desde el día 1, y dependency `require_admin` para las rutas de administración. Los límites cuantitativos (nº máx. de apuntes en free) se validan en el servicio, no en el frontend. El reparto de features entre planes de arriba es provisional y debe ser trivial de cambiar (solo ese archivo).

**Rutas de admin (MVP mínimo):** GET /admin/users (listado paginado), PATCH /admin/users/{id} (cambiar plan/role, desactivar cuenta). Protegidas con `require_admin` y testeadas (un `user` recibe 403). Frontend: vista Admin visible solo para admins. El primer admin se crea por seed/variable de entorno, no por registro público.

**Costura SSO (futuro):** `password_hash` es nullable; tabla `auth_identities` (id, user_id, provider `password|google|github`, provider_user_id, único por provider+provider_user_id). El login por contraseña es hoy el único provider, pero añadir OAuth (Authlib) no tocará el resto del sistema.

**Costura pagos (futuro):** Stripe mutará el campo `plan` vía webhooks de suscripción. Fuera del MVP; el diseño de entitlements ya lo deja preparado. Hasta entonces, el plan se cambia desde las rutas de admin.

## 4. Modelo de datos

Derivado del `defaultDB()` de la app actual:

- **users**: id, email (único), password_hash (nullable), plan (`free|basic|full`), role (`user|admin`), activo (bool), created_at, settings JSONB (dark_mode, etc.)
- **auth_identities**: id, user_id, provider (`password|google|github`), provider_user_id (único por provider+provider_user_id)
- **habit_templates**: id, user_id, tipo (`mental` | `estudio`), texto, orden, activo. Plantilla que se copia a cada sesión nueva.
- **sessions**: id, user_id, fecha (date), indice (int, varias sesiones por día), saved (bool), cool_saved (bool). Única por (user_id, fecha, indice).
- **session_habits**: id, session_id, tipo (`mental` | `estudio` | `cool_extra`), texto, done (bool), orden.
- **cooldowns** (1:1 con session): session_id, rating (1-10), energy (1-10), bien (text), error (text), manana (text). Las "notas extra" del cooldown son `session_habits` con tipo `cool_extra`. Al guardar, el `error` genera/actualiza una fila en `mejoras` (from_cooldown, dedup por source_key).
- **month_goals**: id, user_id, mes (`YYYY-MM`), datos JSONB (volumen, estudio, topics, rutina, revisión mensual — misma forma que el objeto `mes` actual).
- **direction_items**: id, user_id, texto, porque (text, el de *esta* dirección), fecha_objetivo (date, nullable), fecha (date, alta), orden. **Sin `done`**: la dirección marca hacia dónde vas y no se completa con un tick — así lo dice la propia vista del legacy, y `db.dirs.items[]` no guarda ese campo. El `porque` global del usuario (`db.dirs.porqué`) vive en `users.settings["dir_porque"]`.
- **direction_snapshots**: id, user_id, fecha (date), items JSONB (copia congelada: texto + porque de cada dirección), porque (text, el global de ese momento). El legacy empuja una foto en cada guardado de la vista Dirección (`db.dirs.snapshots[]`) y la pestaña Dirección del Historial las lista. `items` es una copia, no una FK: el snapshot sobrevive al borrado de las direcciones que retrata.
- **mejoras**: id, user_id, texto, fecha, archived (bool), from_cooldown (bool), source_key (nullable).
- **streaks**: guardado en users.settings (streak, last_streak) o tabla propia si crece.
- **notes** (módulo Apuntes): id, user_id, titulo, contenido_md (markdown), created_at, updated_at, source (`manual` | `docx_import` | `trello_import`), external_ref (nullable; id de tarjeta de Trello para idempotencia)
- **note_tags**: note_id, tag (texto normalizado). Filtrado por tag en el listado.
- **motivational_phrases**: id, user_id, frase (text). Colección de frases motivacionales del usuario (se añaden desde Warmup); se muestra una por día (rotación determinista por hash de la fecha, igual que el legacy) en Warmup y en el Dashboard.
- **weekly_blocks**: id, user_id, fecha (date), texto, done (bool). Franjas de la agenda semanal del Dashboard (ej. "20:00-22:00 volumen"); la agrupación por semana es solo de UI (semana = lunes de `fecha`), no se guarda una clave de semana en BD. Corresponde a `db.cal[weekKey][dayKey]` del legacy.
- **rest_days**: id, user_id, fecha (date), único por (user_id, fecha). Día marcado como descanso en la agenda semanal (oculta los bloques de ese día). Corresponde a `db.descanso[dayKey]` del legacy — es un campo separado de `cal`, aunque ambos viven en el mismo widget del Dashboard.
- **pt4**: id, user_id, fecha (date), horas (float), manos (int); único por (user_id, fecha). Horas jugadas y nº de manos de un día, importadas del report CSV de PT4 (columnas `fecha, manos, horas`) desde el Dashboard. Reimportar un día reemplaza sus totales. Corresponde a `db.pt4[fecha]` del legacy.
- **estudio_horas**: id, user_id, fecha (date), horas (float); único por (user_id, fecha). Horas de estudio de un día (input manual del Dashboard). Corresponde a `db.estudio_horas[fecha]` del legacy.

## 5. API (prefijo /api/v1)

- **Auth:** POST /auth/register, POST /auth/login, POST /auth/refresh
- **Templates:** GET/PUT /templates
- **Sesiones:** GET /days/{fecha}/sessions, POST /days/{fecha}/sessions, PATCH /sessions/{id}, DELETE /sessions/{id}; POST /sessions/{id}/habits, PATCH /sessions/{id}/habits/{hid}, DELETE /sessions/{id}/habits/{hid}; PUT /sessions/{id}/cooldown
- **Mes:** GET/PUT /months/{YYYY-MM} (GET de un mes inexistente devuelve uno vacío, no 404 — como `getMonthData()` del legacy, que lo crea al vuelo al navegar); GET /months?saved_only= (listado para el Historial)
- **Dirección:** GET /direction (items + porqué global); POST /direction/items, DELETE /direction/items/{id} — como `addDir()`/`delDir()` del legacy, cada ítem se persiste al momento, no hay un "guardar" para la lista; PUT /direction/save (guarda el porqué global y registra un snapshot — el `saveDirs()` del legacy); GET /direction/snapshots (alimenta la pestaña Dirección del Historial)
- **Mejoras:** GET /mejoras?archived=, POST /mejoras, PATCH /mejoras/{id} (archivar), DELETE
- **Ajustes:** GET/PUT /me/settings — `users.settings` (modo oscuro, `dir_porque`, alertas de mes descartadas). El PUT es un **merge por claves**: la columna la comparten claves que escribe el servidor (`streak`, `last_streak`), que no son escribibles desde la API. Sin `require_feature`: los ajustes de cuenta los tiene cualquier plan.
- **Backup:** GET /me/export — todos los datos del usuario (plantilla, sesiones, meses, dirección + snapshots, mejoras, frases, PT4, horas de estudio, ajustes). Es el `exportData()` del legacy, pero con la forma del esquema nuevo, no la de `defaultDB()` — no es el formato que acepta `POST /import/legacy` (§11), es una copia de seguridad para el propio usuario. Sin `require_feature`.
- **Horas de estudio:** GET /estudio-horas?from=&to= (rango; la vista Mes lo acumula), GET/PUT /days/{fecha}/estudio-horas
- **Historial:** GET /history?from=&to= (agregado para la vista historial)
- **Frases motivacionales:** GET /motivational-phrases, POST /motivational-phrases, DELETE /motivational-phrases/{id}
- **Apuntes:** CRUD /notes; GET /notes?tag=&q= (búsqueda simple por título/contenido)
- **Import:** POST /notes/import/docx (multipart), POST /notes/import/trello/api (board_id), POST /notes/import/trello/file (JSON de export de Trello); todos devuelven previsualización + confirmación en segundo paso
- **Export:** POST /notes/export/trello (API real), GET /notes/export/file?format=csv|json, GET /notes/{id}/export/docx, GET /notes/export/docx?tag=&ids=
- **Admin:** GET /admin/users, PATCH /admin/users/{id} (solo role=admin)
- **Migración legacy:** POST /import/legacy — acepta el JSON del localStorage actual y lo vuelca al usuario autenticado (idempotente: re-importar no duplica)
- GET /health

## 6. Frontend — vistas

Las mismas siete de la app actual, más Apuntes: Dashboard, Warmup, Cooldown, Objetivos del mes, Mi dirección, Historial, Apuntes, Configuración. Layout responsive idéntico al legacy: tabs superiores en móvil, sidebar en escritorio (breakpoint 900px). Modo oscuro persistido en settings del usuario.

## 7. Word (.docx) — importación y exportación

**Importación** (backend con `python-docx`):
- Reglas de conversión: Heading 1 → si hay varios H1, cada H1 abre un apunte nuevo (título = texto del H1); si solo hay uno, es el título del documento. H2/H3 → `##`/`###` en markdown. Negritas/cursivas/listas → markdown equivalente. Tablas → tablas markdown. Imágenes: fuera del MVP (se ignoran con aviso).
- La respuesta del endpoint devuelve una **previsualización** (lista de apuntes propuestos) y el usuario confirma antes de persistir.
- Límite: 10 MB por archivo. Validar mimetype real, no solo la extensión.

**Exportación** (backend con `python-docx`, transformación inversa):
- GET /notes/{id}/export/docx → un .docx del apunte (título como Heading 1, markdown convertido a estilos de Word).
- GET /notes/export/docx?tag=&ids= → un único .docx compilado con los apuntes seleccionados o filtrados por tag, cada uno bajo su Heading 1, con tabla de contenidos.
- Propiedad de ida y vuelta: exportar un apunte a .docx y reimportarlo debe producir el mismo contenido (test automatizado de round-trip).

## 8. Trello — importación y exportación (ambas vías cada una)

**Exportación:**
- **Vía API:** el usuario guarda su API key + token de Trello en Configuración (cifrados en BD). Exportar = crear (o reutilizar) un board "Apuntes de Póker", una lista por tag, una tarjeta por apunte (nombre = título, descripción = contenido markdown). Manejar rate limits de la API de Trello con reintentos.
- **Vía archivo:** descarga CSV (columnas: título, tags, contenido) y JSON con la estructura completa.

**Importación:**
- **Vía API:** el usuario elige uno de sus boards; cada tarjeta se convierte en un apunte (título = nombre de la tarjeta, contenido = descripción, tag = nombre de la lista). Previsualización + confirmación antes de persistir, igual que el import de Word.
- **Vía archivo:** subida del JSON de export nativo de Trello (menú del board → imprimir y exportar → JSON); mismo mapeo tarjeta→apunte, lista→tag.
- Idempotencia: reimportar el mismo board no duplica apuntes (se identifica por id de tarjeta de Trello, guardado en `notes.external_ref`).

## 9. Fuera del MVP (explícitamente)

Imágenes en apuntes, colaboración/compartir entre usuarios, app móvil nativa, importación desde HM3, sincronización bidireccional con Trello, recuperación de contraseña por email (se añade al desplegar).

(La importación desde PT4 —CSV de horas/manos por día— sí está dentro: tabla `pt4`, importación desde el Dashboard. Ver §4.)

## 10. Criterios de verificación (lo que significa "hecho")

- `docker compose up` levanta db + backend + frontend; GET /health → 200.
- `pytest` en backend en verde, incluyendo: tests de aislamiento multiusuario, tests de entitlements (usuario `free` recibe 403 en un endpoint `full`; cambiar el plan desbloquea), tests de admin (un `user` recibe 403 en /admin/*), test del parser docx con un fixture real en `tests/fixtures/ejemplo.docx`, test de idempotencia del import legacy.
- `npm run build` del frontend sin errores de tipos.
- Flujo manual completo: registro → login → crear sesión de hoy → completar warmup → guardar cooldown → verlo en historial.

## 11. Migración de mis datos actuales

Script/endpoint que toma el export JSON del localStorage de la app legacy (estructura `defaultDB`: template, dias, mes, dirs, mejoras, streak) y lo mapea al esquema nuevo. El HTML legacy se conserva en `legacy/index.html` como referencia de UI y de lógica.

Además de los campos de `defaultDB()`, el import también debe mapear estos campos ad-hoc (no están en `defaultDB()` pero existen en exports reales de usuarios que ya usaron esas funciones del legacy — confirmado en `legacy/mis-datos.json`):

- `frases` (array de strings) → `motivational_phrases` (una fila por frase).
- `cal` (`{weekKey: {dayKey: [bloques]}}`) → `weekly_blocks` (una fila por bloque, aplanando la clave de semana — solo se necesita `fecha`).
- `descanso` (`{dayKey: true}`) → `rest_days` (una fila por día marcado).
- `pt4` (`{fecha: {horas, manos}}`) → `pt4` (una fila por día).
- `estudio_horas` (`{fecha: horas}`) → `estudio_horas` (una fila por día).
- `dirs.snapshots` (array de `{fecha, items, porqué}`) → `direction_snapshots` (una fila por snapshot). No está en `defaultDB()`: lo crea `saveDirs()` en el primer guardado de la vista Dirección.
