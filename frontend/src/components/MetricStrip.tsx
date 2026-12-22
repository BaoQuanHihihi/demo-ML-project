import { Card } from '@/components/ui/card'
import { cn } from '@/lib/utils'

export interface Metric {
  readonly label: string
  readonly value: string
  readonly hints?: readonly string[]
  /** Con số chính của trang: chữ lớn hơn hẳn. */
  readonly primary?: boolean
}

interface MetricStripProps {
  readonly label: string
  readonly metrics: readonly Metric[]
  /** Class `grid-cols-*` chia bề ngang cho các chỉ số. */
  readonly columns: string
}

/** Các chỉ số trong một thẻ, ngăn bằng vạch; nhãn, số và ghi chú của mọi cột thẳng hàng nhau. */
export function MetricStrip({ label, metrics, columns }: MetricStripProps) {
  return (
    <Card className="py-0">
      <section aria-label={label} className={cn('grid grid-rows-[auto_auto_auto] divide-x', columns)}>
        {metrics.map((metric) => (
          <div key={metric.label} className="row-span-3 grid grid-rows-subgrid gap-y-1 px-4 py-3.5">
            <span className={cn('text-base text-muted-foreground', metric.primary && 'font-semibold text-foreground')}>
              {metric.label}
            </span>
            <span
              className={cn(
                'self-end leading-none font-semibold tracking-tight tabular-nums',
                metric.primary ? 'text-6xl font-bold' : 'text-[2rem]',
              )}
            >
              {metric.value}
            </span>
            <span className="text-sm text-muted-foreground">
              {metric.hints?.map((hint) => (
                <span key={hint} className="block">
                  {hint}
                </span>
              ))}
            </span>
          </div>
        ))}
      </section>
    </Card>
  )
}
