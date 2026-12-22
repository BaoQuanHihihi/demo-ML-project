/** Sinh CSV kết quả ở trình duyệt. Ô chỉ là số và tên lớp cố định nên không cần bọc ngoặc kép. */
import { CLASS_NAMES } from '@/lib/classColors'
import { isWrong } from './table'
import type { BatchRow } from './types'

function cells(row: BatchRow, hasLabels: boolean): readonly (string | number | boolean)[] {
  const labels = hasLabels ? [row.true_class ?? '', !isWrong(row)] : []
  // `#` đếm từ 1 như bảng trên web; `probabilities` xếp theo class_id = thứ tự CLASS_NAMES.
  return [row.row + 1, row.pred_class, row.confidence, ...labels, ...row.probabilities]
}

export function toResultsCsv(rows: readonly BatchRow[], hasLabels: boolean): string {
  const header = [
    '#',
    'pred_class',
    'confidence',
    ...(hasLabels ? ['true_class', 'correct'] : []),
    ...CLASS_NAMES.map((name) => `prob_${name}`),
  ]
  const lines = [header, ...rows.map((row) => cells(row, hasLabels))]
  return `${lines.map((line) => line.join(',')).join('\n')}\n`
}

export function resultsFileName(uploaded: string): string {
  return `${uploaded.replace(/\.csv$/i, '')}_results.csv`
}

export function downloadCsv(fileName: string, csv: string): void {
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  link.click()
  URL.revokeObjectURL(url)
}
