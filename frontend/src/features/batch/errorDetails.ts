/** Chuyển `details` của lỗi API (dòng lỗi hoặc lỗi trường) thành các dòng chữ ngắn để hiển thị. */

const MAX_LINES = 20
const MISSING_COLUMN_ISSUE = 'thiếu cột'

interface DescribeOptions {
  /** Bỏ các mục "thiếu cột" (đã hiển thị riêng thành danh sách tên cột). */
  readonly skipMissingColumns?: boolean
}

function isMissingColumn(item: unknown): item is { field: string; issue: string } {
  if (typeof item !== 'object' || item === null) return false
  const { field, issue } = item as Record<string, unknown>
  return typeof field === 'string' && issue === MISSING_COLUMN_ISSUE
}

function describeOne(item: unknown): string | null {
  if (typeof item !== 'object' || item === null) return null
  const { row, reason, field, issue } = item as Record<string, unknown>
  if (typeof row === 'number' && typeof reason === 'string') return `Dòng ${row + 1}: ${reason}`
  if (typeof field === 'string' && typeof issue === 'string') return `${field}: ${issue}`
  return null
}

export function describeDetails(details: unknown, options: DescribeOptions = {}): string[] {
  if (!Array.isArray(details)) return []
  const kept = options.skipMissingColumns ? details.filter((item) => !isMissingColumn(item)) : details
  return kept.map(describeOne).filter((line): line is string => line !== null).slice(0, MAX_LINES)
}

/** Tên các cột bị thiếu, theo thứ tự backend trả (= thứ tự cột CSV gốc). */
export function missingColumns(details: unknown): string[] {
  if (!Array.isArray(details)) return []
  return details.filter(isMissingColumn).map((item) => item.field)
}
