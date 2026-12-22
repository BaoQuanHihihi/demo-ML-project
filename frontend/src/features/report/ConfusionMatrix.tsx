import { useState } from 'react'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { formatNumber, formatPercent } from '@/features/predict/format'
import { normalizeRows, type CountMatrix } from './matrix'

type CellMode = 'absolute' | 'normalized'

interface ConfusionMatrixProps {
  /** Tên lớp theo thứ tự hàng/cột. */
  readonly labels: readonly string[]
  /** `counts[thật][dự đoán]`. */
  readonly counts: CountMatrix
  /** Đơn vị đếm (ví dụ "dòng"), dùng trong tooltip và aria-label. */
  readonly unit: string
}

const MAX_SHADE = 0.85

function cellStyle(share: number, onDiagonal: boolean) {
  // Đường chéo màu xanh (đúng), ngoài đường chéo màu đỏ (nhầm); độ đậm = tỉ lệ trong hàng.
  const rgb = onDiagonal ? '37, 99, 235' : '220, 38, 38'
  return { backgroundColor: `rgba(${rgb}, ${Math.min(share, 1) * MAX_SHADE})` }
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
          <TabsTrigger value="absolute">Số tuyệt đối</TabsTrigger>
          <TabsTrigger value="normalized">Chuẩn hóa theo hàng</TabsTrigger>
        </TabsList>
      </Tabs>
      <div className="overflow-x-auto">
        <table aria-label={`Confusion matrix (${unit})`} className="w-full border-collapse text-sm tabular-nums">
          <thead>
            <tr>
              <th scope="col" className="p-1 text-left font-normal text-muted-foreground">
                Thật ↓ / Dự đoán →
              </th>
              {labels.map((label) => (
                <th key={label} scope="col" className="p-1 text-center font-medium">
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
                    className="border border-background p-1 text-center"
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
    </div>
  )
}
