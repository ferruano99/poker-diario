import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api, type SessionOut } from '../lib/api'
import { dateStr } from '../lib/dates'

// Estado y datos compartidos por Warmup y Cooldown: navegación por día,
// selección de sesión, y las mutaciones de crear/borrar sesión del día.
export function useDaySessions() {
  const queryClient = useQueryClient()
  const [dayOffset, setDayOffset] = useState(0)
  const [sessIdx, setSessIdx] = useState(0)

  const fecha = dateStr(dayOffset)
  const sessionsKey = ['sessions', fecha]

  const { data, isLoading, error } = useQuery({
    queryKey: sessionsKey,
    queryFn: () => api.getDaySessions(fecha),
  })

  const invalidate = () =>
    queryClient.invalidateQueries({ queryKey: sessionsKey })

  const createSession = useMutation({
    mutationFn: () => api.createSession(fecha),
    onSuccess: (created) => {
      setSessIdx(created.indice)
      invalidate()
    },
  })
  const deleteSession = useMutation({
    mutationFn: (sessionId: number) => api.deleteSession(sessionId),
    onSuccess: () => {
      setSessIdx((i) => Math.max(0, i - 1))
      invalidate()
    },
  })

  const sessions = data ?? []
  const idx = Math.min(sessIdx, Math.max(0, sessions.length - 1))
  const session: SessionOut | undefined = sessions[idx]

  function changeDay(delta: number): void {
    setDayOffset((o) => o + delta)
    setSessIdx(0)
  }
  function goToday(): void {
    setDayOffset(0)
    setSessIdx(0)
  }

  return {
    fecha,
    sessions,
    idx,
    session,
    isLoading,
    error,
    invalidate,
    changeDay,
    goToday,
    selectSession: setSessIdx,
    createSession,
    deleteSession,
  }
}
