import { MetricStrip } from '@/components/MetricStrip'
import type { BatchMetrics } from './types'

/** Accuracy và Macro-F1 theo luồng (mỗi dòng raw là một luồng) của lô có nhãn. */
export function BatchMetricCards({ metrics }: { readonly metrics: BatchMetrics }) {
  return (
    <MetricStrip
      label="Chỉ số của lô"
      columns="grid-cols-2"
      metrics={[
        { label: 'Accuracy', value: metrics.accuracy.toFixed(4), hints: ['Tỉ lệ luồng đoán đúng'] },
        {
          label: 'Macro-F1 theo luồng',
          value: metrics.macro_f1.toFixed(4),
          hints: ['Mỗi dòng là một luồng; trung bình F1 trên các lớp có mặt trong lô'],
        },
      ]}
    />
  )
}
