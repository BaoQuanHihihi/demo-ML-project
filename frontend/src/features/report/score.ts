import type { MeanStd } from './types'

const SCORE_DIGITS = 4

/** Điểm F1 / recall hiển thị 4 chữ số thập phân ở mọi bảng của trang kết quả. */
export function formatScore(value: number): string {
  return value.toFixed(SCORE_DIGITS)
}

/** Độ lệch chuẩn làm tròn ra 0: mọi seed cho cùng kết quả, không cần ghi "± 0.0000". */
export function isConstant({ std }: MeanStd): boolean {
  return Number(formatScore(std)) === 0
}

/** Trung bình ± độ lệch chuẩn qua các seed, ví dụ `0.7682 ± 0.0020`; không dao động thì chỉ ghi trung bình. */
export function formatMeanStd(score: MeanStd): string {
  const mean = formatScore(score.mean)
  return isConstant(score) ? mean : `${mean} ± ${formatScore(score.std)}`
}
