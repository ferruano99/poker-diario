import type { SessionOut } from './api'

// Réplica de renderHistDias() del legacy: solo cuentan las sesiones
// guardadas (warmup o cooldown), y el ratio de hábitos excluye las
// notas extra del cooldown (cool_extra).
export function savedSessions(sessions: SessionOut[]): SessionOut[] {
  return sessions.filter((s) => s.saved || s.cool_saved)
}

export function habitStats(sessions: SessionOut[]): { done: number; total: number } {
  const habits = savedSessions(sessions).flatMap((s) =>
    s.habits.filter((h) => h.tipo !== 'cool_extra'),
  )
  return { done: habits.filter((h) => h.done).length, total: habits.length }
}

export function avgRating(sessions: SessionOut[]): number | null {
  const ratings = savedSessions(sessions)
    .map((s) => s.cooldown?.rating)
    .filter((r): r is number => r != null)
  if (!ratings.length) return null
  return ratings.reduce((a, b) => a + b, 0) / ratings.length
}
