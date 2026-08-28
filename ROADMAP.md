# ROADMAP — Poker Diario

Cada slice = una sesión de Claude Code. Flujo por sesión:
`/clear` → Plan Mode (Shift+Tab) con el prompt del slice → revisar y aprobar plan → implementar → verificación en verde → commit → marcar el slice aquí → `/clear`.

Regla: si en una sesión corriges lo mismo más de 2 veces, `/clear` y reempezar el slice con un prompt que incorpore lo aprendido.

---

## Slice 0 — Esqueleto del monorepo
- [x] Completado

```
Lee @spec.md (secciones 1, 2 y 10) y @ROADMAP.md. Genera el esqueleto:
backend FastAPI con GET /health, frontend Vite+React+TS vacío,
docker-compose con Postgres 16, pyproject con uv, config de pytest/ruff/mypy,
y CI de GitHub Actions (§2). Todo configurable por variables de entorno.
No implementes modelos ni vistas.
Verificación: docker compose up levanta los 3 servicios y
curl localhost:8000/api/v1/health devuelve 200.
Al terminar, ejecuta /init para generar CLAUDE.md y añade las reglas
de trabajo de la sección "Reglas" de este roadmap.
```

## Slice 1 — Auth + planes + roles
- [x] Completado

```
Lee @spec.md (§3, §4: users y auth_identities) y @CLAUDE.md.
Implementa: registro, login y refresh con JWT; modelo users con plan y
role; tabla auth_identities (provider password por ahora);
entitlements.py con PLAN_FEATURES y las dependencies require_feature()
y require_admin(); seed del primer admin por variable de entorno.
Verificación: pytest en verde incluyendo — aislamiento entre usuarios,
free recibe 403 en una feature de full, cambiar plan desbloquea,
user recibe 403 en require_admin.
```

## Slice 2 — Admin mínimo
- [x] Completado

```
Lee @spec.md (§3 rutas de admin, §5) y @CLAUDE.md.
Implementa GET /admin/users (paginado) y PATCH /admin/users/{id}
(plan, role, activo), protegidos con require_admin, más la vista Admin
en el frontend visible solo para admins.
Verificación: pytest (403 para user normal) y flujo manual: login como
admin seed → cambiar el plan de un usuario de prueba.
```

## Slice 3 — Warmup de punta a punta
- [x] Completado

```
Lee @spec.md (§4: habit_templates, sessions, session_habits; §5, §6)
y la vista Warmup de @legacy/index.html como referencia exacta de UI
y comportamiento (plantillas, sesiones múltiples por día, hábitos
mental/estudio, guardar).
Implementa modelo → endpoints → componentes React de la vista Warmup.
Verificación: pytest de los endpoints + flujo manual completo:
crear sesión de hoy, marcar hábitos, guardar, recargar y persiste.
```

## Slice 4 — Cooldown
- [x] Completado

```
Lee @spec.md (§4: cooldowns) y la vista Cooldown de @legacy/index.html
(checklist extra, rating, energía, reflexiones bien/error/mañana,
generación de mejoras desde el cooldown).
Mismo patrón que el slice 3. Verificación: pytest + flujo manual.
```

## Slice 5 — Dashboard + Historial
- [x] Completado

```
Lee @spec.md (§5: /history) y las vistas Dashboard e Historial de
@legacy/index.html (incluye lógica de streak).
Implementa el endpoint agregado de historial y ambas vistas.
Verificación: pytest del agregado + comparación visual con el legacy.
```

## Slice 6 — Objetivos del mes + Dirección + Mejoras + Config
- [x] Completado

> Al cerrar este slice se auditó el app contra `legacy/index.html` vista por vista.
> Los huecos y divergencias que quedan están inventariados en **`PARIDAD-LEGACY.md`**
> y recogidos abajo como slices 11–13. Léelo antes de la slice 7: hay una dependencia dura
> (los modelos `weekly_blocks`/`rest_days` que el import necesita).

```
Lee @spec.md (§4: month_goals, direction_items, mejoras) y las vistas
Mes, Dirección y Config de @legacy/index.html (incluye alerta de fin
de mes y archivo de mejoras). Implementa modelos, endpoints y vistas.
Verificación: pytest + flujo manual.
```

## Slice 7 — Import legacy (mis datos reales)
- [x] Completado

> **Dependencia (ver `PARIDAD-LEGACY.md` §0):** el `mis-datos.json` real incluye `cal` y
> `descanso`, que mapean a `weekly_blocks` y `rest_days` — tablas que **aún no existen**.
> Créalas (spec §4) antes o dentro de este slice, o el import de esos campos no tiene destino.
> La UI de la agenda semanal puede esperar (slice 12); las tablas no.

```
Lee @spec.md (§11), @PARIDAD-LEGACY.md (§0) y las funciones
defaultDB/migrateDB de @legacy/index.html. Crea primero los modelos
weekly_blocks y rest_days (spec §4) si no existen. Implementa
POST /import/legacy que acepta el JSON del localStorage y lo mapea al
esquema nuevo, idempotente, incluyendo cal→weekly_blocks y
descanso→rest_days.
Verificación: test con un fixture JSON real en tests/fixtures/ —
importar dos veces no duplica; los totales (días, sesiones, mejoras,
bloques de agenda, días de descanso) coinciden con el fixture.
```

## Slice 8 — Apuntes: CRUD + Word (ida y vuelta)
- [x] Completado

```
Lee @spec.md (§4: notes y note_tags, §5, §7) y @CLAUDE.md.
Implementa el CRUD de apuntes con tags y búsqueda, la vista Apuntes,
y el import/export de .docx según §7 (import con previsualización +
confirmación; export individual y compilado por tag).
Verificación: pytest incluyendo el test de round-trip de §7 y el
límite de apuntes del plan free (403/422 al superarlo).
```

## Slice 9 — Trello completo
- [ ] Completado

```
Lee @spec.md (§8) y @CLAUDE.md. Implementa las 4 combinaciones:
export por API y por archivo (CSV/JSON), import por API (elegir board,
previsualizar, confirmar) y por archivo JSON de Trello. Credenciales
de Trello cifradas en settings. Idempotencia por external_ref.
Verificación: pytest con la API de Trello mockeada (httpx mock) —
no llamar a la API real en tests. Gating: export_trello solo en full.
```

## Slice 10 — Endurecer
- [ ] Completado

```
Revisa el backend como un senior escéptico: manejo de errores
consistente, validación de inputs, logging estructurado, queries N+1,
y cualquier endpoint sin su require_feature/require_admin.
No añadas features. Dame primero la lista de hallazgos ordenada por
severidad; arregla tras mi OK.
```

---

# Paridad con el legacy (post-slice 6)

Slices que cierran los huecos detectados al auditar el app contra `legacy/index.html`.
El detalle completo (qué hace el legacy, qué hay ahora, referencias `legacy:NNNN`) está en
**`PARIDAD-LEGACY.md`** — léelo antes de empezar cualquiera de estos. Los modelos de la
agenda (11) son además dependencia de la slice 7.

## Slice 11 — Agenda semanal + día de descanso (UI)
- [ ] Completado

```
Lee @PARIDAD-LEGACY.md (§1.1) y la agenda semanal de @legacy/index.html
(renderCalInDash, toggleCalBlock, toggleDescanso). Los modelos
weekly_blocks y rest_days deberían existir ya (creados en la slice 7);
si no, créalos primero (spec §4). Implementa endpoints CRUD de bloques
y toggle de descanso, y la tarjeta de agenda semanal en el Dashboard
(rejilla de 7 días, navegación por semanas, spots por día, toggle
Descanso que oculta los bloques).
Verificación: pytest (aislamiento A/B) + flujo manual contra el legacy.
```

## Slice 12 — Paridad de UX del Dashboard y Warmup
- [ ] Completado

```
Lee @PARIDAD-LEGACY.md (§2.1, §2.2, §3.1). Implementa: (a) toast
compartido useToast() montado en Layout, para dar feedback en todas las
vistas como el legacy; (b) banner de racha también en Warmup (§2.2);
(c) decide con el usuario si el Dashboard recupera la navegación por día
del legacy (§2.1) o si se documenta como divergencia deliberada en
spec.md. No inventes features nuevas: paridad, no ampliación.
```

## Slice 13 — Config completo (import + reset) y plantilla
- [ ] Completado

```
Lee @PARIDAD-LEGACY.md (§1.2, §2.3). Implementa en Config el import de
backup y el reset ("zona de peligro") del legacy, teniendo en cuenta la
asimetría de formatos con /me/export vs /import/legacy (§1.2) — decide
con el usuario qué formato acepta el import de Config. Decide también si
se expone un editor de la plantilla de hábitos (§2.3) o se documenta como
feature preparada y no expuesta. Endpoint destructivo (reset) con doble
confirmación en la UI y su propio require_feature si aplica.
```

