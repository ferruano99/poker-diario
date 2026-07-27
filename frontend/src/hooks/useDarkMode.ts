import { useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { api } from '../lib/api'

/** Aplica `body.dark` desde users.settings.dark_mode y expone un toggle.
 *
 * Comparte la query ['settings'] con MonthEndAlert: un solo fetch, y el
 * toggle desde Config se refleja al instante en cualquier vista montada
 * (todas aplican la clase vía el mismo efecto).
 */
export function useDarkMode(): { darkMode: boolean; toggle: () => void; isPending: boolean } {
  const queryClient = useQueryClient()
  const { data } = useQuery({ queryKey: ['settings'], queryFn: () => api.getSettings() })
  const darkMode = data?.dark_mode ?? false

  useEffect(() => {
    document.body.classList.toggle('dark', darkMode)
  }, [darkMode])

  const mut = useMutation({
    mutationFn: (next: boolean) => api.putSettings({ dark_mode: next }),
    onSuccess: (result) => queryClient.setQueryData(['settings'], result),
  })

  function toggle(): void {
    mut.mutate(!darkMode)
  }

  return { darkMode, toggle, isPending: mut.isPending }
}
