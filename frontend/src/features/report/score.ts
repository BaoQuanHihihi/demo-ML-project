import type { MeanStd } from './types'

const SCORE_DIGITS = 4

/** Điểm F1 / recall hiển thị 4 chữ số thập phân ở mọi bảng của trang kết quả. */
export function formatScore(value: number): string {
  return value.toFixed(SCORE_DIGITS)
}

/** Trung bình ± độ lệch chuẩn qua các seed, ví dụ `0.7682 ± 0.0020`. */
export function formatMeanStd({ mean, std }: MeanStd): string {
  return `${formatScore(mean)} ± ${formatScore(std)}`
}
