import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '../lib/api'
import { dateStr } from '../lib/dates'
import { activeFraseIdx } from '../lib/frases'

// Réplica de renderFrases()/prevFrase()/nextFrase() del legacy. `manualIdx` es
// la navegación ‹ › local a cada vista (no se persiste, como el legacy).
export function useFrases() {
  const queryClient = useQueryClient()
  const [manualIdx, setManualIdx] = useState<number | null>(null)

  const { data, isLoading, error } = useQuery({
    queryKey: ['phrases'],
    queryFn: () => api.listPhrases(),
  })

  const phrases = data ?? []
  const total = phrases.length
  const idx = activeFraseIdx(total, dateStr(0), manualIdx)
  const frase = idx >= 0 ? phrases[idx].frase : ''

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ['phrases'] })

  const addPhrase = useMutation({
    mutationFn: (texto: string) => api.addPhrase(texto),
    onSuccess: () => {
      setManualIdx(total) // como el legacy: al añadir, muestra la recién creada (última)
      invalidate()
    },
  })

  const deletePhrase = useMutation({
    mutationFn: (id: number) => api.deletePhrase(id),
    onSuccess: () => {
      setManualIdx(null) // vuelve a la rotación por fecha
      invalidate()
    },
  })

  function prev(): void {
    if (total === 0) return
    setManualIdx((idx - 1 + total) % total)
  }
  function next(): void {
    if (total === 0) return
    setManualIdx((idx + 1) % total)
  }

  return {
    phrases,
    total,
    idx,
    frase,
    isLoading,
    error,
    prev,
    next,
    addPhrase,
    deletePhrase,
  }
}
