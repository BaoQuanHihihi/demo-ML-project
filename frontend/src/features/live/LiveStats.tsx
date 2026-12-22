import { formatNumber, formatPercent } from '@/features/predict/format'
import { MetricCard } from '@/features/report/MetricCards'
import type { Totals } from './liveData'
import type { FlowStream } from './useFlowStream'

function rateText({ status, rate }: Pick<FlowStream, 'status' | 'rate'>): string {
  if (status === 'live') return `${rate} luồng/s`
  if (status === 'paused') return 'Tạm dừng'
  return '—'
}

interface LiveStatsProps {
  readonly totals: Totals
  readonly status: FlowStream['status']
  readonly rate: number
}

export function LiveStats({ totals, status, rate }: LiveStatsProps) {
  const accuracy = totals.total === 0 ? '—' : formatPercent(totals.correct / totals.total)
  return (
    <section aria-label="Số đếm" className="grid grid-cols-4 gap-4">
      <MetricCard label="Tổng luồng" value={formatNumber(totals.total)} hint="Từ lúc bắt đầu hoặc đặt lại" />
      <MetricCard label="Cảnh báo" value={formatNumber(totals.alerts)} hint="Dự đoán khác Benign" />
      <MetricCard label="Tỷ lệ đúng" value={accuracy} hint="Chỉ trên các luồng đã phát" />
      <MetricCard label="Đang phát" value={rateText({ status, rate })} hint="Dự đoán thật tại backend" />
    </section>
  )
}
