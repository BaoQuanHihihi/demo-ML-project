import { SectionCard } from '@/components/SectionCard'
import { formatNumber } from '@/features/predict/format'
import type { BatchResponse } from './types'

const MAX_REASONS = 20

function Stat({ label, value }: { readonly label: string; readonly value: string }) {
  return (
    <div className="flex flex-col gap-1 px-4 py-2.5">
      <dt className="text-base text-muted-foreground">{label}</dt>
      <dd className="text-[2rem] leading-none font-semibold tracking-tight tabular-nums">{value}</dd>
    </div>
  )
}

/** Danh sách lý do loại, mở sẵn và thu gọn được. */
function RejectedRows({ result }: { readonly result: BatchResponse }) {
  const hiddenReasons = result.n_rejected - result.rejected.length
  return (
    <details open>
      <summary className="cursor-pointer rounded-sm text-base font-medium">
        Lý do loại (tối đa {MAX_REASONS} dòng đầu; số dòng tính từ 1, không kể dòng tiêu đề)
      </summary>
      <ul aria-label="Dòng bị loại" className="mt-2 list-inside list-disc columns-2 gap-x-8 text-base">
        {result.rejected.map((item) => (
          <li key={item.row} className="break-inside-avoid">
            Dòng {formatNumber(item.row + 1)}: {item.reason}
          </li>
        ))}
      </ul>
      {hiddenReasons > 0 && (
        <p className="mt-1 text-sm text-muted-foreground">… và {formatNumber(hiddenReasons)} dòng lỗi khác.</p>
      )}
    </details>
  )
}

/** Số dòng hợp lệ / bị loại (kèm lý do) và thời gian xử lý. */
export function BatchSummary({ result }: { readonly result: BatchResponse }) {
  return (
    <SectionCard title="Tóm tắt">
      <dl className="-mx-(--card-spacing) grid grid-cols-4 divide-x border-t pt-1">
        <Stat label="Tổng số dòng" value={formatNumber(result.n_rows)} />
        <Stat label="Dòng hợp lệ" value={formatNumber(result.n_valid)} />
        <Stat label="Dòng bị loại" value={formatNumber(result.n_rejected)} />
        <Stat label="Thời gian xử lý" value={`${formatNumber(result.elapsed_ms)} ms`} />
      </dl>
      {result.n_rejected > 0 && <RejectedRows result={result} />}
    </SectionCard>
  )
}
