import { MetricCard } from '@/features/report/MetricCards'
import type { BatchMetrics } from './types'

/** Accuracy và Macro-F1 theo luồng (mỗi dòng raw là một luồng) của lô có nhãn. */
export function BatchMetricCards({ metrics }: { readonly metrics: BatchMetrics }) {
  return (
    <section aria-label="Chỉ số của lô" className="grid grid-cols-2 gap-4">
      <MetricCard label="Accuracy" value={metrics.accuracy.toFixed(4)} hint="Tỉ lệ luồng đoán đúng" />
      <MetricCard
        label="Macro-F1 theo luồng"
        value={metrics.macro_f1.toFixed(4)}
        hint="Mỗi dòng là một luồng; trung bình F1 trên các lớp có mặt trong lô"
      />
    </section>
  )
}
