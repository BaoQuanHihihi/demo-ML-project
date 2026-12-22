/** Lọc và phân trang bảng kết quả — hàm thuần, không đổi dữ liệu đầu vào. */
import type { BatchRow } from './types'

export const PAGE_SIZE = 50

export interface Page {
  readonly items: readonly BatchRow[]
  /** Chỉ số trang (từ 0) sau khi kẹp vào khoảng hợp lệ. */
  readonly page: number
  readonly pageCount: number
  readonly total: number
  /** Số thứ tự 1-based của dòng đầu / cuối trang (0 khi rỗng). */
  readonly from: number
  readonly to: number
}

/** Dòng sai = có nhãn thật và khác lớp dự đoán. Dòng không nhãn không bao giờ "sai". */
export function isWrong(row: BatchRow): boolean {
  return row.true_class !== null && row.true_class !== row.pred_class
}

export interface RowFilters {
  readonly onlyWrong: boolean
  /** `null` = mọi lớp. */
  readonly predClass: BatchRow['pred_class'] | null
}

export function filterRows(rows: readonly BatchRow[], { onlyWrong, predClass }: RowFilters): readonly BatchRow[] {
  if (!onlyWrong && predClass === null) return rows
  return rows.filter((row) => (!onlyWrong || isWrong(row)) && (predClass === null || row.pred_class === predClass))
}

export function clampPage(page: number, pageCount: number): number {
  return Math.min(Math.max(page, 0), Math.max(pageCount - 1, 0))
}

export function paginate(rows: readonly BatchRow[], page: number, pageSize = PAGE_SIZE): Page {
  const pageCount = Math.max(Math.ceil(rows.length / pageSize), 1)
  const current = clampPage(page, pageCount)
  const start = current * pageSize
  const items = rows.slice(start, start + pageSize)
  return {
    items,
    page: current,
    pageCount,
    total: rows.length,
    from: items.length === 0 ? 0 : start + 1,
    to: start + items.length,
  }
}
