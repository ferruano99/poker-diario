# Paridad con el legacy — huecos y divergencias pendientes

Inventario de todo lo que el app nuevo **aún no replica** de `legacy/index.html`, o
donde **diverge** de él. Producido comparando vista por vista el legacy contra el estado
de la rama tras cerrar el slice 6 (Mes, Dirección, Mejoras, Config). Las líneas citadas
(`legacy:NNNN`) son de `legacy/index.html`.

Regla de lectura: el legacy es la referencia canónica de UI y comportamiento
(ver `CLAUDE.md`). Cada punto dice **qué hace el legacy**, **qué hay ahora** y **dónde
encaja**. Al cerrar cada punto, táchalo aquí y menciónalo en el commit.

---

## 0. Antes de nada: dependencia dura de la slice 7

`POST /import/legacy` (slice 7) debe volcar el `mis-datos.json` real, que **incluye
`cal`, `descanso`, `pt4`, `estudio_horas` y `frases`** (confirmado en
`legacy/mis-datos.json`, ver `spec.md` §11). De esos:

- `pt4`, `estudio_horas`, `frases` → ya tienen su tabla y su endpoint (slices 3–5).
- **`cal` → `weekly_blocks` y `descanso` → `rest_days` NO existen todavía** (ver §1.1).

**Conclusión:** los modelos `weekly_blocks` y `rest_days` (§1.1) hay que crearlos
**antes o dentro** de la slice 7, o el import de `cal`/`descanso` no tiene destino.
La UI de la agenda semanal puede ir después, pero las tablas no.

---

## 1. Funcionalidad entera que falta

### 1.1. Agenda semanal + día de descanso (Dashboard) — EL HUECO GRANDE

- **Legacy:** rejilla de 7 días bajo el Dashboard (`renderCalInDash`, `legacy:2430`).
  Cada día tiene bloques/"spots" de agenda (ej. "20:00-22:00 volumen") que se añaden con
  un prompt (`promptCalBlock`, `legacy:2517`), se tickan (`toggleCalBlock`, `legacy:2474`)
  y se borran (`delCalBlock`, `legacy:2478`). Cada día tiene además un toggle **"Descanso"**
  (`toggleDescanso`, `legacy:2482`) que, activo, oculta los bloques y marca el día como
  descanso. Navegación por semanas (`calWeekOffset`), la semana = lunes de la fecha.
- **Ahora:** los **modelos `weekly_blocks` y `rest_days` ya existen** (creados en la
  slice 7, con su migración; el import legacy los rellena). Siguen faltando los
  **endpoints CRUD y la UI** de la agenda semanal (slice 11).
- **Modelo (ya especificado en `spec.md` §4, sin construir):**
  - `weekly_blocks`: id, user_id, fecha (date), texto, done (bool). La agrupación por
    semana es solo de UI (semana = lunes de `fecha`); no se guarda clave de semana.
  - `rest_days`: id, user_id, fecha (date), único por (user_id, fecha).
- **Encaje:** modelos → **slice 7 o antes** (dependencia de import, §0). UI de la agenda
  → puede ir en su propio bloque después del import. Estilos: el legacy trae `.cal-grid`,
  `.cal-day-card`, `.cal-block`, `.cal-rest-*` (`legacy:346` y ss.; dark en `legacy:616-635`).

### 1.2. Config — Importar backup y "Zona de peligro" (reset)

- **Legacy:** `importData()` (`legacy:2599`) restaura un backup JSON reemplazando todo
  (con `confirm`); `resetAll()` (`legacy:2617`) borra todo con doble confirmación.
  Ambos en la vista Ajustes (`legacy:1091-1111`).
- **Ahora:** Config solo tiene modo oscuro + `GET /me/export`. Import y reset se dejaron
  fuera a propósito al planificar el slice 6.
- **Ojo con la asimetría de formatos (importante para la slice 7):**
  - `GET /me/export` (slice 5) produce JSON con la **forma del esquema nuevo**.
  - `POST /import/legacy` (slice 7) consume el JSON del **localStorage legacy** (forma
    `defaultDB`).
  - **No son el mismo formato ni son intercambiables.** Un "importar backup" en Config
    tendría que consumir el formato de `/me/export`, que es un endpoint distinto del de
    migración legacy. Decidir en la slice 7 si el "import backup" del legacy se cubre con
    `/import/legacy`, con un import del formato nuevo, o con ambos.
- **Encaje:** el import de datos es natural en la slice 7; el reset (`DELETE /me/data`)
  es un endpoint destructivo aparte, decidir si entra.

---

## 2. Divergencias de comportamiento

### 2.1. El Dashboard perdió la navegación por día

- **Legacy:** el Dashboard tiene `date-nav` (‹ › Hoy, `legacy:730-735`) y muestra el
  **"Resumen del día"** del día navegado: números de PT4 y horas de estudio **de ese día**
  (`renderDash`, la tarjeta `dash-pt4-body`).
- **Ahora:** el Dashboard está fijado a hoy. No se puede retroceder de día. `Pt4Card`
  muestra solo los números de hoy + un mini-gráfico de 7 días.
- **Además (cambio de diseño, no copia):** el Dashboard nuevo **añade** una tira
  **"Últimos 7 días"** con hábitos done/total y rating por día, que el legacy **no tenía**.
- **Encaje:** decisión de producto. Si se quiere paridad, reañadir `date-nav` al Dashboard
  y que la tarjeta de resumen siga al día navegado. Si no, dejar constancia de que es una
  divergencia deliberada y anotarla en `spec.md`.

### 2.2. Banner de racha ausente en Warmup

- **Legacy:** el banner "🔥 N días seguidos" se muestra en el Dashboard **y** en Warmup
  (`streak-el`, `renderWarm` `legacy:1447-1450`).
- **Ahora:** solo aparece en el Dashboard (`DashboardPage`). Warmup no lo muestra.
- **Encaje:** arreglo pequeño en `WarmupPage.tsx` (el dato `user.streak` ya está disponible
  vía `useAuth`). Candidato a "quick win".

### 2.3. Plantilla de hábitos: endpoints sin editor

- **Legacy:** el campo `template` de `defaultDB` está **muerto** — `newSessionFromTemplate()`
  (`legacy:1299`) devuelve arrays **vacíos**. En el legacy, cada sesión nueva nace vacía y
  añades los hábitos a mano ese día.
- **Ahora:** el backend implementa `habit_templates` de verdad (`GET/PUT /templates`, y se
  copian a cada sesión nueva — ver `CLAUDE.md`), pero **no hay UI para editar la plantilla**.
- **Efecto neto para el usuario:** sesiones vacías en ambos (la plantilla está vacía por
  defecto y no hay pantalla que la rellene). Pero el app nuevo tiene una feature a medias:
  endpoints vivos sin editor.
- **Encaje:** o se construye un editor de plantilla (pantalla o sección en Config/Warmup),
  o se documenta que es una feature preparada pero no expuesta. No es un bug.

---

## 3. Detalles menores / UX transversal

### 3.1. Feedback con toast casi ausente

- **Legacy:** lanza un `toast(...)` (`legacy:2627`) en casi cada acción: "Añadido ✓",
  "Guardado ✓", "Warmup guardado ✓", "Marcado como trabajado ✓", "Backup descargado ✓"…
- **Ahora:** solo `MesPage` usa toast (se añadió el CSS `.toast` en el slice 6). El resto
  de vistas se apoyan en que cambie la etiqueta del botón o se recargue la lista.
- **Encaje:** es la diferencia de UX más transversal. Un `useToast()` compartido montado en
  `Layout` cubriría todas las vistas de una vez. Candidato a bloque de pulido.

### 3.2. Cabecera

- **Legacy:** tiene un `<header>` con barra de título.
- **Ahora:** el título de marca ("♠ Poker Diario") vive dentro de la nav (`Layout.tsx`).
- **Encaje:** cosmético. Probablemente no merece cambio.

### 3.3. Modal de prompt genérico

- **Legacy:** modal de input reutilizable (`showPrompt`, `legacy:2494`), pero **solo** lo
  usa la agenda semanal para añadir bloques.
- **Encaje:** irrelevante hasta que se construya la agenda (§1.1). Si se hace la agenda en
  React, se puede resolver con un input inline en vez de portar el modal.

---

## 4. Lo que SÍ está fiel (no re-auditar)

Para no perder tiempo revisando lo que ya coincide con el legacy:

- **Warmup:** columnas mental/estudio, anillo de progreso, añadir/tickar/borrar hábitos,
  guardar (+ racha en `users.settings`), sesiones múltiples por día, frases con rotación
  determinista por hash de fecha (`lib/frases.ts` ≙ `hashDate` del legacy).
- **Cooldown:** resumen read-only del warmup, notas extra (`cool_extra`), ratings 1-10,
  las tres reflexiones (bien/error/mañana), y la generación idempotente de mejora desde el
  error (dedup por `source_key`).
- **Mes:** objetivos, acumulado PT4/estudio contra objetivo con los colores del legacy,
  topics, rutina, modal de revisión, banner de fin de mes. (Divergencia deliberada: **añade**
  `manos_obj`, que el legacy no tenía — ya en `spec.md` §4.)
- **Dirección:** ítems con porqué y fecha objetivo (badge de días restantes), porqué global,
  guardado con snapshot. (Divergencia deliberada: **sin `done`**, siguiendo al legacy y no al
  `spec.md` original — ya reflejado en `spec.md` §4.)
- **Historial:** las tres pestañas (Meses / Días / Dirección).
- **Config:** modo oscuro (persistido en `users.settings`) y export de backup.
- **Mejoras:** CRUD + tarjeta "A mejorar" del Dashboard (badge 📋 fecha vs ✍️ Manual).

---

## Resumen de encaje por prioridad

| # | Hueco | Tipo | Encaje |
|---|-------|------|--------|
| 1.1 | Agenda semanal + día de descanso (modelos) | Falta entero | **Slice 7 o antes** (dep. import) |
| 1.1 | Agenda semanal (UI) | Falta entero | Bloque propio tras import |
| 1.2 | Import backup + reset (Config) | Falta entero | Slice 7 / decidir |
| 2.1 | Dashboard sin navegación por día | Divergencia | Decisión de producto |
| 2.2 | Racha ausente en Warmup | Divergencia | Quick win |
| 2.3 | Editor de plantilla de hábitos | Feature a medias | Decidir |
| 3.1 | Toasts casi ausentes | UX | Bloque de pulido |
| 3.2 | Cabecera | Cosmético | Probablemente no |
| 3.3 | Modal prompt genérico | Menor | Con la agenda |
