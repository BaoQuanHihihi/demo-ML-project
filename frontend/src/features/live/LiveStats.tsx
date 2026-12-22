import type { ReactNode } from 'react'
import { formatNumber, formatPercent } from '@/features/predict/format'
import type { Totals } from './liveData'
import type { FlowStream } from './useFlowStream'

function rateText({ status, rate }: Pick<FlowStream, 'status' | 'rate'>): ReactNode {
  if (status === 'live') {
    return (
      <span>
        {rate} <span className="text-lg font-medium">luồng/s</span>
      </span>
    )
  }
  if (status === 'paused') return <span className="text-2xl leading-10">Tạm dừng</span>
  return '—'
}

/** Chấm nhấp nháy: nhìn từ xa cũng biết luồng còn đang chảy. */
function LiveDot() {
  return (
    <span aria-hidden className="relative flex size-2.5">
      <span className="absolute inset-0 rounded-full bg-success motion-safe:animate-ping" />
      <span className="relative size-2.5 rounded-full bg-success" />
    </span>
  )
}

interface StatProps {
  readonly label: string
  readonly value: ReactNode
  readonly hint: string
  readonly marker?: ReactNode
}

function Stat({ label, value, hint, marker }: StatProps) {
  return (
    <div className="flex min-w-0 flex-col px-3.5 py-3">
      <span className="text-base text-muted-foreground">{label}</span>
      <span className="flex items-center gap-2 text-[2rem] leading-tight font-semibold tracking-tight whitespace-nowrap tabular-nums">
        {value}
        {marker}
      </span>
      <span className="text-sm text-muted-foreground">{hint}</span>
    </div>
  )
}

interface LiveStatsProps {
  readonly totals: Totals
  readonly status: FlowStream['status']
  readonly rate: number
}

export function LiveStats({ totals, status, rate }: LiveStatsProps) {
  const accuracy = totals.total === 0 ? '—' : formatPercent(totals.correct / totals.total)
  return (
    <section aria-label="Số đếm" className="grid grid-cols-[1fr_1fr_1fr_1.2fr] divide-x border-b">
      <Stat label="Tổng luồng" value={formatNumber(totals.total)} hint="Từ lúc bắt đầu" />
      <Stat label="Cảnh báo" value={formatNumber(totals.alerts)} hint="Khác Benign" />
      <Stat label="Tỷ lệ đúng" value={accuracy} hint="Luồng đã phát" />
      <Stat
        label="Đang phát"
        value={rateText({ status, rate })}
        hint="Dự đoán thật"
        marker={status === 'live' && <LiveDot />}
      />
    </section>
  )
}
