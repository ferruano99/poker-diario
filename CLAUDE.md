# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

**Poker Diario** — a personal poker-routine tracker being rebuilt from a single-file
vanilla-JS app (`legacy/index.html`, localStorage) into a multi-user web app: FastAPI +
Postgres backend and a React + Vite + TypeScript frontend, in one monorepo. A new
module, **Apuntes** (poker notes), adds two-way import/export with Word `.docx` and Trello.

Two documents are the source of truth. Read them before doing anything:

- **`spec.md`** — the full contract (stack, data model, API surface, entitlements, import/export rules, acceptance criteria). Sections are referenced by number (`§3`, `§4`…) throughout the roadmap.
- **`ROADMAP.md`** — the build plan. Work is split into **slices 0–10**, each one Claude Code session. Each slice has a ready-made prompt and a checkbox; **tick the checkbox in `ROADMAP.md` when a slice is done.**

`legacy/index.html` is the **canonical reference for UI and behavior** — replicate its
UX exactly, and port its logic (`defaultDB`, `migrateDB`, streak calc, session model)
rather than reinventing it. `legacy/mis-datos.json` is the user's real localStorage
export (gitignored) used to validate the legacy-import slice.

### Current state

Current state: see the checkboxes in ROADMAP.md — that is the single source of truth for what exists.

## Toolchain & commands

Monorepo: backend commands run inside `backend/`, frontend commands inside `frontend/`.
Backend deps are managed by **`uv`** (`uv sync` to install; `uv run <cmd>` to execute in the
env). Defined by `spec.md` §2 and §10.

- **Run everything:** `docker compose up` → 3 services (db / backend / frontend). Health check: `curl localhost:8000/api/v1/health` → 200.
- **Backend** (Python 3.12), from `backend/`:
  - Tests: `uv run pytest` — single test: `uv run pytest tests/test_file.py::test_name`
  - Lint: `uv run ruff check` (selects `E,F,I,UP,B`, line length 100)
  - Types: `uv run mypy .` (**strict**; `alembic/` excluded)
  - Migrations: `uv run alembic revision --autogenerate -m "..."` / `uv run alembic upgrade head`
- **Frontend** (React 18 + Vite + TS), from `frontend/`: `npm install`, then `npm run build`
  (= `tsc --noEmit && vite build`) must pass with **no type errors**; `npm run dev` for the dev
  server; `npm run typecheck` for a standalone `tsc --noEmit`. Server state via TanStack Query.
- **CI** (GitHub Actions, `.github/workflows/ci.yml`): backend = pytest + mypy + ruff; frontend = tsc + build.

Config is 100% environment variables (12-factor) so cloud deploy stays trivial. Each service has
its own `.env.example`; the SQLAlchemy URL uses the `postgresql+psycopg://` (psycopg 3) driver.

## Architecture that spans files

- **Entitlements, not plan checks.** Code must **never branch on `user.plan` directly.** The plan→feature map lives in `backend/app/core/entitlements.py` (`PLAN_FEATURES` + `has_feature`) — the ONLY place the split is defined, provisional, and must stay trivial to edit. The *enforcement* is separate: the FastAPI dependencies `require_feature("import_docx")`, `require_admin`, and `get_current_user` live in `backend/app/api/deps.py`. Every new feature ships with its `require_feature()` from day one.
- **Two independent axes on `users`:** `plan` (`free|basic|full`) gates product features; `role` (`user|admin`) gates admin routes via `require_admin`. An admin can hold any plan. First admin is seeded via env var, never via public registration.
- **Multi-user isolation is a hard invariant.** Every row hangs off `user_id`; no endpoint may return another user's data. Isolation is covered by tests (user B cannot see user A's data). Quantitative limits (e.g. free plan's 20-note cap) are enforced in the service layer, not the frontend.
- **Auth with future SSO seam.** JWT access+refresh, argon2/bcrypt hashes. `users.password_hash` is nullable and an `auth_identities` table (provider `password|google|github`) exists from the start — adding OAuth later touches nothing else. Stripe will later mutate `plan` via webhooks; until then plan changes go through admin routes.
- **Data model lineage.** The schema (`spec.md` §4) is derived directly from the legacy `defaultDB()`: `template`→`habit_templates`, `dias`→`sessions`+`session_habits`, cooldown fields→`cooldowns`, `mes`→`month_goals` (JSONB), `dirs`→`direction_items`, `mejoras`→`mejoras`, streak→`users.settings`. Keep the mapping faithful; `POST /import/legacy` must be idempotent (re-import never duplicates).
- **Import/export idempotency.** Word round-trip (export→reimport yields identical content) and Trello import (dedup by Trello card id in `notes.external_ref`) are correctness properties with dedicated tests. Trello API tests use a mocked httpx — never hit the real API. Trello credentials are stored encrypted.

## Backend layout & conventions (scaffolded in slice 0 — copy these patterns)

- **App factory.** `app/main.py` exposes `create_app() -> FastAPI` and a module-level `app = create_app()`. Uvicorn target is `app.main:app`. CORS is wired here from settings.
- **Routers.** Each resource is a module under `app/api/v1/` exposing an `APIRouter` named `router`. Wire it into the aggregate `api_router` in `app/api/v1/__init__.py` (`api_router.include_router(...)`). `main.py` mounts `api_router` under `settings.api_v1_prefix` (`/api/v1`) — individual routers must NOT repeat the prefix.
- **Settings.** `app/core/config.py` — `Settings(BaseSettings)` read from env/`.env`, accessed via the `@lru_cache`d `get_settings()`. Add new config as typed fields here; never read `os.environ` elsewhere.
- **DB session & auth deps.** `app/core/db.py` — `engine`, `SessionLocal`, and the `get_db()` FastAPI dependency (one session per request). `app/api/deps.py` is the auth/gating hub: `get_current_user` (decodes the Bearer JWT, rejects inactive users), the `require_feature`/`require_admin` guards, and the `Annotated` aliases `CurrentUser` and `DbSession`. Prefer those aliases in signatures (`user: CurrentUser`, `db: DbSession`) over spelling out `Depends(...)`.
- **Services & schemas.** Business logic lives in `app/services/` (functions take an explicit `db: Session`, `flush()` but do NOT `commit()` — the router commits); routers stay thin. Response models are Pydantic schemas in `app/schemas/` with `ConfigDict(from_attributes=True)`; endpoints return the ORM object and let `response_model` serialize it (see `UserOut`).
- **Migrations.** `backend/alembic/` is live; every schema change ships an autogenerated revision (mypy excludes `alembic/`). Import all models into Alembic's metadata so autogenerate sees them.
- **Local vs Docker DB URL.** There are no `.env.example` templates (removed as dead weight — this is a single-developer repo); real, gitignored `.env` files exist at `backend/.env` (backend running on the host → `DATABASE_URL` points at `@localhost:<port>`) and at the repo root (used by `docker compose up` → `DATABASE_URL` points at `@db:5432`, the in-container hostname). Don't cross them.
- **Tests.** `backend/tests/`, pytest + `fastapi.testclient.TestClient`, against a **real Postgres** (`conftest.py` creates/drops the schema on the session `engine`; start `docker compose up db` first). Reuse the shared fixtures instead of hand-rolling setup: `db` (per-test session, savepoint-isolated via `join_transaction_mode="create_savepoint"` so app-code `commit()`s roll back cleanly), `make_user(*, plan=, role=)` → `(user, token)` for authed requests, and `client` (a `TestClient` with `get_db` overridden to the test session).

## Frontend layout & conventions (established in slices 1–4 — copy these patterns)

- **Composition root.** `src/main.tsx` nests providers in a fixed order: `QueryClientProvider` → `BrowserRouter` → `AuthProvider` → `App`. `src/App.tsx` holds the route table plus two guard components, `RequireAuth` and `RequireAdmin`, that redirect to `/login` (or show a permissions message) while `AuthProvider`'s `loading` flag is settling.
- **API client.** `src/lib/api.ts` is the single place that knows the backend base URL (`VITE_API_URL`) and attaches the Bearer token; every request goes through its `request<T>()` helper, which throws a typed `ApiError` (status + detail) on non-2xx. Add new backend calls as methods on the exported `api` object, not as ad-hoc `fetch()`s in components. JWTs live in `tokenStore` (thin `localStorage` wrapper), not component state.
- **Auth state.** `src/auth/AuthContext.tsx` exposes `useAuth()` (`user`, `loading`, `login`, `logout`) backed by `api.me()`/`tokenStore`. Guards and `Layout` read it; don't re-derive auth state elsewhere.
- **Pages, components, hooks.** One file per view under `src/pages/` (e.g. `WarmupPage.tsx`, `CooldownPage.tsx`); shared chrome (nav shell) in `src/components/Layout.tsx`; cross-view data/mutation logic goes in `src/hooks/` as a TanStack Query hook (e.g. `useDaySessions` — shared by Warmup and Cooldown, holds day/session navigation state plus the create/delete-session mutations) rather than being duplicated per page.
- **Registering a new view.** A new page needs a route in `App.tsx` (wrapped in `RequireAuth`/`RequireAdmin` + `Layout` as appropriate) and an entry in the `LINKS` array in `components/Layout.tsx` — that array is explicitly where nav items for upcoming slices (Dashboard, Historial, Mes, Dirección, Config...) get added.

## Working rules (from ROADMAP.md "Reglas")

- **Plan before implementing** — propose the plan and wait for the user's OK.
- **Never disable a test to make it pass.** If you think a test is wrong, say so.
- Type hints are mandatory; SQL is always parameterized.
- Small diffs — one commit per logical change.
- Every new feature is born with its `require_feature()`.
- When a slice is complete, tick its checkbox in `ROADMAP.md`.
- If you fix the same thing more than twice in a session, `/clear` and restart the slice with a prompt that bakes in what you learned.
- If implementation diverges from spec.md by a deliberate decision, update spec.md in the same commit.
