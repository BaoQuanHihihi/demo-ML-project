import { useState } from 'react'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { formatNumber, formatPercent } from '@/features/predict/format'
import { cellShade, normalizeRows, type CountMatrix } from './matrix'

type CellMode = 'absolute' | 'normalized'

interface ConfusionMatrixProps {
  /** Tên lớp theo thứ tự hàng/cột. */
  readonly labels: readonly string[]
  /** `counts[thật][dự đoán]`. */
  readonly counts: CountMatrix
  /** Đơn vị đếm (ví dụ "dòng"), dùng trong tooltip và aria-label. */
  readonly unit: string
}

function cellStyle(share: number, onDiagonal: boolean) {
  // Đường chéo màu nhấn (đúng), ngoài đường chéo màu danger (nhầm); độ đậm = tỉ lệ trong hàng.
  const color = onDiagonal ? 'var(--primary)' : 'var(--danger)'
  return { backgroundColor: `color-mix(in oklab, ${color} ${cellShade(share)}%, transparent)` }
}

function cellText(mode: CellMode, count: number, share: number): string {
  if (count === 0) return '·'
  return mode === 'absolute' ? formatNumber(count) : formatPercent(share)
}

/** Confusion matrix N×N có công tắc số tuyệt đối ↔ chuẩn hóa theo hàng (recall). Dùng lại ở trang Phân tích hàng loạt. */
export function ConfusionMatrix({ labels, counts, unit }: ConfusionMatrixProps) {
  const [mode, setMode] = useState<CellMode>('absolute')
  const shares = normalizeRows(counts)

  return (
    <div className="flex flex-col gap-3">
      <Tabs value={mode} onValueChange={(value) => setMode(value as CellMode)}>
        <TabsList aria-label="Kiểu hiển thị ô">
          <TabsTrigger value="absolute" className="px-3">Số tuyệt đối</TabsTrigger>
          <TabsTrigger value="normalized" className="px-3">Chuẩn hóa theo hàng</TabsTrigger>
        </TabsList>
      </Tabs>
      <div className="-mx-(--card-spacing) overflow-x-auto">
        <table aria-label={`Confusion matrix (${unit})`} className="w-full border-collapse text-sm tabular-nums [&_tr>*:first-child]:pl-4 [&_tr>*:last-child]:pr-4">
          <thead>
            <tr className="border-y bg-muted text-muted-foreground">
              <th scope="col" className="px-1 py-2 text-left font-medium">
                Thật ↓ / Dự đoán →
              </th>
              {labels.map((label) => (
                <th key={label} scope="col" className="px-1 py-2 text-center font-medium">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {counts.map((row, i) => (
              <tr key={labels[i]}>
                <th scope="row" className="whitespace-nowrap p-1 text-left font-medium">
                  {labels[i]}
                </th>
                {row.map((count, j) => (
                  <td
                    key={labels[j]}
                    title={`Thật: ${labels[i]}, Dự đoán: ${labels[j]}, n = ${formatNumber(count)} ${unit}`}
                    className="border border-card p-1 text-center"
                    style={cellStyle(shares[i][j], i === j)}
                  >
                    {cellText(mode, count, shares[i][j])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-muted-foreground">
        Ô xanh trên đường chéo là đoán đúng, ô đỏ là nhầm; màu càng đậm thì tỉ lệ trong hàng càng cao.
      </p>
    </div>
  )
}
