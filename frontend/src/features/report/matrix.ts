/** Phép toán thuần trên ma trận đếm (hàng = lớp thật, cột = lớp dự đoán). */

export type CountMatrix = readonly (readonly number[])[]

/** Chia mỗi ô cho tổng hàng (= recall ở đường chéo); hàng rỗng giữ nguyên 0. */
export function normalizeRows(counts: CountMatrix): number[][] {
  return counts.map((row) => {
    const total = row.reduce((sum, value) => sum + value, 0)
    return row.map((value) => (total === 0 ? 0 : value / total))
  })
}

export function matrixTotal(counts: CountMatrix): number {
  return counts.reduce((sum, row) => sum + row.reduce((inner, value) => inner + value, 0), 0)
}
