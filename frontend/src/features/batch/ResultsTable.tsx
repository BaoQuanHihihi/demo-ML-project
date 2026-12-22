import { Check, X } from 'lucide-react'
import { useState } from 'react'
import { ClassBadge } from '@/components/ClassBadge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatNumber, formatPercent } from '@/features/predict/format'
import { downloadCsv, resultsFileName, toResultsCsv } from './exportCsv'
import { ResultsFilters } from './ResultsFilters'
import { RowDetailDialog } from './RowDetailDialog'
import { filterRows, isWrong, paginate, type RowFilters } from './table'
import type { BatchRow } from './types'

interface ResultsTableProps {
  readonly rows: readonly BatchRow[]
  readonly hasLabels: boolean
  /** Tên file tải lên, dùng đặt tên file kết quả. */
  readonly fileName: string
}

const NO_FILTERS: RowFilters = { onlyWrong: false, predClass: null }

function VerdictCell({ row }: { readonly row: BatchRow }) {
  if (row.true_class === null) return <span aria-label="Không có nhãn">—</span>
  return isWrong(row) ? (
    <span className="inline-flex items-center gap-1 text-red-700">
      <X aria-hidden className="size-4" />
      <span>Sai</span>
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 text-green-700">
      <Check aria-hidden className="size-4" />
      <span>Đúng</span>
    </span>
  )
}

/** Bảng kết quả từng dòng, 50 dòng/trang: lọc, tải CSV, bấm một dòng để xem chi tiết. */
export function ResultsTable({ rows, hasLabels, fileName }: ResultsTableProps) {
  const [filters, setFilters] = useState(NO_FILTERS)
  const [requestedPage, setRequestedPage] = useState(0)
  const [selected, setSelected] = useState<BatchRow | null>(null)
  const view = paginate(filterRows(rows, filters), requestedPage)

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-4">
        <CardTitle className="text-lg">Kết quả từng dòng</CardTitle>
        <div className="flex flex-wrap items-center justify-end gap-4">
          <ResultsFilters
            rows={rows}
            hasLabels={hasLabels}
            filters={filters}
            onChange={(next) => {
              setFilters(next)
              setRequestedPage(0)
            }}
          />
          <Button onClick={() => downloadCsv(resultsFileName(fileName), toResultsCsv(rows, hasLabels))}>
            Tải CSV kết quả
          </Button>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <table aria-label="Kết quả từng dòng" className="w-full border-collapse text-base tabular-nums">
          <thead>
            <tr className="border-b text-left text-sm text-muted-foreground">
              <th scope="col" className="py-2 font-medium">#</th>
              <th scope="col" className="py-2 font-medium">Lớp dự đoán</th>
              <th scope="col" className="py-2 text-right font-medium">Độ tin cậy</th>
              {hasLabels && <th scope="col" className="py-2 pl-6 font-medium">Nhãn thật</th>}
              {hasLabels && <th scope="col" className="py-2 font-medium">Kết quả</th>}
            </tr>
          </thead>
          <tbody>
            {view.items.map((row) => (
              <tr
                key={row.row}
                className="cursor-pointer border-b last:border-0 hover:bg-muted"
                onClick={() => setSelected(row)}
              >
                <td className="py-1.5">
                  {/* Nút để mở bằng bàn phím; cú bấm nổi lên `onClick` của dòng. */}
                  <button type="button" className="underline" aria-label={`Xem chi tiết dòng ${row.row + 1}`}>
                    {formatNumber(row.row + 1)}
                  </button>
                </td>
                <td className="py-1.5"><ClassBadge name={row.pred_class} /></td>
                <td className="py-1.5 text-right">{formatPercent(row.confidence)}</td>
                {hasLabels && (
                  <td className="py-1.5 pl-6">{row.true_class ? <ClassBadge name={row.true_class} /> : '—'}</td>
                )}
                {hasLabels && <td className="py-1.5"><VerdictCell row={row} /></td>}
              </tr>
            ))}
          </tbody>
        </table>
        {view.total === 0 && <p className="py-4 text-center text-muted-foreground">Không có dòng nào để hiển thị.</p>}
        <nav aria-label="Phân trang" className="flex items-center justify-between text-base">
          <span>
            {formatNumber(view.from)}–{formatNumber(view.to)} / {formatNumber(view.total)} dòng
          </span>
          <span className="flex items-center gap-3">
            <Button variant="outline" disabled={view.page === 0} onClick={() => setRequestedPage(view.page - 1)}>
              Trang trước
            </Button>
            <span>
              Trang {view.page + 1} / {view.pageCount}
            </span>
            <Button
              variant="outline"
              disabled={view.page >= view.pageCount - 1}
              onClick={() => setRequestedPage(view.page + 1)}
            >
              Trang sau
            </Button>
          </span>
        </nav>
        <p className="text-sm text-muted-foreground">Bấm một dòng để xem chi tiết và giải thích SHAP.</p>
      </CardContent>
      <RowDetailDialog row={selected} onClose={() => setSelected(null)} />
    </Card>
  )
}
