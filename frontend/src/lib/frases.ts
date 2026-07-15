// Puerto de hashDate()/getActiveFraseIdx() del legacy: rotación determinista
// por fecha, con override manual opcional (navegación ‹ › que no se persiste).

export function hashDate(fecha: string): number {
  let h = 0
  for (let i = 0; i < fecha.length; i++) h = (h * 31 + fecha.charCodeAt(i)) & 0xffff
  return h
}

export function activeFraseIdx(total: number, fecha: string, manualIdx: number | null): number {
  if (total === 0) return -1
  if (manualIdx !== null) return ((manualIdx % total) + total) % total
  return hashDate(fecha) % total
}
