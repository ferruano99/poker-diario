import { createContext, useContext, useState, type Dispatch, type ReactNode, type SetStateAction } from 'react'

// Warmup y Cooldown navegan el mismo día/sesión — si cada página tuviera su
// propio useState, cambiar de pestaña "perdería" la sesión seleccionada
// (ej. con varias sesiones al día, Cooldown volvía siempre a la Sesión 1).
interface DayNavState {
  dayOffset: number
  sessIdx: number
  setDayOffset: Dispatch<SetStateAction<number>>
  setSessIdx: Dispatch<SetStateAction<number>>
}

const DayNavContext = createContext<DayNavState | null>(null)

export function DayNavProvider({ children }: { children: ReactNode }) {
  const [dayOffset, setDayOffset] = useState(0)
  const [sessIdx, setSessIdx] = useState(0)

  return (
    <DayNavContext.Provider value={{ dayOffset, sessIdx, setDayOffset, setSessIdx }}>
      {children}
    </DayNavContext.Provider>
  )
}

export function useDayNav(): DayNavState {
  const ctx = useContext(DayNavContext)
  if (!ctx) throw new Error('useDayNav debe usarse dentro de <DayNavProvider>')
  return ctx
}
