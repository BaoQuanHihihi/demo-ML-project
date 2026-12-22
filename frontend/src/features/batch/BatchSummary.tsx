import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatNumber } from '@/features/predict/format'
import type { BatchResponse } from './types'

const MAX_REASONS = 20

function Stat({ label, value }: { readonly label: string; readonly value: string }) {
  return (
    <div className="flex flex-col">
      <dt className="text-sm text-muted-foreground">{label}</dt>
      <dd className="text-2xl font-semibold tabular-nums">{value}</dd>
    </div>
  )
}

/** Số dòng hợp lệ / bị loại (kèm lý do) và thời gian xử lý. */
export function BatchSummary({ result }: { readonly result: BatchResponse }) {
  const hiddenReasons = result.n_rejected - result.rejected.length
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Tóm tắt</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <dl className="grid grid-cols-4 gap-4">
          <Stat label="Tổng số dòng" value={formatNumber(result.n_rows)} />
          <Stat label="Dòng hợp lệ" value={formatNumber(result.n_valid)} />
          <Stat label="Dòng bị loại" value={formatNumber(result.n_rejected)} />
          <Stat label="Thời gian xử lý" value={`${formatNumber(result.elapsed_ms)} ms`} />
        </dl>
        {result.n_rejected > 0 && (
          <div>
            <h3 className="text-base font-medium">
              Lý do loại (tối đa {MAX_REASONS} dòng đầu; số dòng tính từ 1, không kể dòng tiêu đề)
            </h3>
            <ul aria-label="Dòng bị loại" className="mt-1 list-disc pl-5 text-base">
              {result.rejected.map((item) => (
                <li key={item.row}>
                  Dòng {formatNumber(item.row + 1)}: {item.reason}
                </li>
              ))}
            </ul>
            {hiddenReasons > 0 && (
              <p className="mt-1 text-sm text-muted-foreground">… và {formatNumber(hiddenReasons)} dòng lỗi khác.</p>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
