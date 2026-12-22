import { Check, Download, X } from 'lucide-react'
import { useState } from 'react'
import { ClassBadge } from '@/components/ClassBadge'
import { DataTable } from '@/components/DataTable'
import { SectionCard } from '@/components/SectionCard'
import { Button } from '@/components/ui/button'
import { formatNumber, formatPercent } from '@/features/predict/format'
import { downloadCsv, resultsFileName, toResultsCsv } from './exportCsv'
import { ResultsFilters } from './ResultsFilters'
import { RowDetailDialog } from './RowDetailDialog'
import { filterRows, isWrong, paginate, type Page, type RowFilters } from './table'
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
    <span className="inline-flex items-center gap-1 text-danger">
      <X aria-hidden className="size-4" />
      <span>Sai</span>
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 text-success">
      <Check aria-hidden className="size-4" />
      <span>Đúng</span>
    </span>
  )
}

interface RowsProps {
  readonly rows: readonly BatchRow[]
  readonly hasLabels: boolean
  readonly onSelect: (row: BatchRow) => void
}

function Rows({ rows, hasLabels, onSelect }: RowsProps) {
  return rows.map((row) => (
    <tr key={row.row} className="cursor-pointer hover:bg-accent" onClick={() => onSelect(row)}>
      <td className="py-1.5">
        {/* Nút để mở bằng bàn phím; cú bấm nổi lên `onClick` của dòng. */}
        <button
          type="button"
          className="rounded-sm font-medium text-primary underline underline-offset-3"
          aria-label={`Xem chi tiết dòng ${row.row + 1}`}
        >
          {formatNumber(row.row + 1)}
        </button>
      </td>
      <td className="py-1.5"><ClassBadge name={row.pred_class} /></td>
      <td className="py-1.5 text-right">{formatPercent(row.confidence)}</td>
      {hasLabels && <td className="py-1.5 pl-8!">{row.true_class ? <ClassBadge name={row.true_class} /> : '—'}</td>}
      {hasLabels && <td className="py-1.5"><VerdictCell row={row} /></td>}
    </tr>
  ))
}

function Pagination({ view, onPage }: { readonly view: Page; readonly onPage: (page: number) => void }) {
  return (
    <nav aria-label="Phân trang" className="flex items-center justify-between text-base tabular-nums">
      <span>
        {formatNumber(view.from)}–{formatNumber(view.to)} / {formatNumber(view.total)} dòng
      </span>
      <span className="flex items-center gap-3">
        <Button variant="outline" size="lg" disabled={view.page === 0} onClick={() => onPage(view.page - 1)}>
          Trang trước
        </Button>
        <span>
          Trang {view.page + 1} / {view.pageCount}
        </span>
        <Button variant="outline" size="lg" disabled={view.page >= view.pageCount - 1} onClick={() => onPage(view.page + 1)}>
          Trang sau
        </Button>
      </span>
    </nav>
  )
}

/** Bảng kết quả từng dòng, 50 dòng/trang: lọc, tải CSV, bấm một dòng để xem chi tiết. */
export function ResultsTable({ rows, hasLabels, fileName }: ResultsTableProps) {
  const [filters, setFilters] = useState(NO_FILTERS)
  const [requestedPage, setRequestedPage] = useState(0)
  const [selected, setSelected] = useState<BatchRow | null>(null)
  const view = paginate(filterRows(rows, filters), requestedPage)

  function changeFilters(next: RowFilters) {
    setFilters(next)
    setRequestedPage(0)
  }

  const controls = (
    <div className="flex flex-wrap items-center justify-end gap-4">
      <ResultsFilters rows={rows} hasLabels={hasLabels} filters={filters} onChange={changeFilters} />
      <Button size="lg" className="text-base" onClick={() => downloadCsv(resultsFileName(fileName), toResultsCsv(rows, hasLabels))}>
        <Download aria-hidden />
        Tải CSV kết quả
      </Button>
    </div>
  )

  return (
    <>
      <SectionCard title="Kết quả từng dòng" action={controls} note="Bấm một dòng để xem chi tiết và giải thích SHAP.">
        <DataTable
          label="Kết quả từng dòng"
          head={
            <>
              <th scope="col">#</th>
              <th scope="col">Lớp dự đoán</th>
              <th scope="col" className="text-right">Độ tin cậy</th>
              {hasLabels && <th scope="col" className="pl-8!">Nhãn thật</th>}
              {hasLabels && <th scope="col">Kết quả</th>}
            </>
          }
        >
          <Rows rows={view.items} hasLabels={hasLabels} onSelect={setSelected} />
        </DataTable>
        {view.total === 0 && <p className="py-4 text-center text-muted-foreground">Không có dòng nào để hiển thị.</p>}
        <Pagination view={view} onPage={setRequestedPage} />
      </SectionCard>
      <RowDetailDialog row={selected} onClose={() => setSelected(null)} />
    </>
  )
}
