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
- [ ] Completado

```
Lee @spec.md (§3 rutas de admin, §5) y @CLAUDE.md.
Implementa GET /admin/users (paginado) y PATCH /admin/users/{id}
(plan, role, activo), protegidos con require_admin, más la vista Admin
en el frontend visible solo para admins.
Verificación: pytest (403 para user normal) y flujo manual: login como
admin seed → cambiar el plan de un usuario de prueba.
```

## Slice 3 — Warmup de punta a punta
- [ ] Completado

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
- [ ] Completado

```
Lee @spec.md (§4: cooldowns) y la vista Cooldown de @legacy/index.html
(checklist extra, rating, energía, reflexiones bien/error/mañana,
generación de mejoras desde el cooldown).
Mismo patrón que el slice 3. Verificación: pytest + flujo manual.
```

## Slice 5 — Dashboard + Historial
- [ ] Completado

```
Lee @spec.md (§5: /history) y las vistas Dashboard e Historial de
@legacy/index.html (incluye lógica de streak).
Implementa el endpoint agregado de historial y ambas vistas.
Verificación: pytest del agregado + comparación visual con el legacy.
```

## Slice 6 — Objetivos del mes + Dirección + Mejoras + Config
- [ ] Completado

```
Lee @spec.md (§4: month_goals, direction_items, mejoras) y las vistas
Mes, Dirección y Config de @legacy/index.html (incluye alerta de fin
de mes y archivo de mejoras). Implementa modelos, endpoints y vistas.
Verificación: pytest + flujo manual.
```

## Slice 7 — Import legacy (mis datos reales)
- [ ] Completado

```
Lee @spec.md (§11) y las funciones defaultDB/migrateDB de
@legacy/index.html. Implementa POST /import/legacy que acepta el JSON
del localStorage y lo mapea al esquema nuevo, idempotente.
Verificación: test con un fixture JSON real en tests/fixtures/ —
importar dos veces no duplica; los totales (días, sesiones, mejoras)
coinciden con el fixture.
```

## Slice 8 — Apuntes: CRUD + Word (ida y vuelta)
- [ ] Completado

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

