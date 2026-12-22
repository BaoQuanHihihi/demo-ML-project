/** Vạch chia trục tròn số (bội của `step`) bao hết mọi giá trị, ít nhất một khoảng. */
export function roundTicks(values: readonly number[], step: number): number[] {
  // Làm tròn thương số trước khi floor/ceil: 0.7 / 0.1 = 6.999999999999999.
  const units = values.map((value) => Number((value / step).toFixed(6)))
  const first = Math.floor(Math.min(...units))
  const last = Math.max(Math.ceil(Math.max(...units)), first + 1)
  return Array.from({ length: last - first + 1 }, (_, i) => Number(((first + i) * step).toFixed(6)))
}
