import { ClassBadge } from '@/components/ClassBadge'
import { classColor } from '@/lib/classColors'
import { cn } from '@/lib/utils'
import { formatPercent } from './format'
import { ResultSection } from './ResultSection'
import type { ClassProbability } from './types'

interface ProbabilityChartProps {
  readonly probabilities: readonly ClassProbability[]
  readonly predictedName: string
}

/** Cột ngang xác suất 10 lớp (thứ tự do server trả: giảm dần). */
export function ProbabilityChart({ probabilities, predictedName }: ProbabilityChartProps) {
  return (
    <ResultSection title="Xác suất 10 lớp">
      <ul aria-label="Xác suất từng lớp" className="flex flex-col gap-0.5">
        {probabilities.map((item) => (
          <li
            key={item.class_id}
            className={cn(
              'grid grid-cols-[8rem_1fr_4rem] items-center gap-3 text-base leading-6',
              item.class_name === predictedName && 'font-semibold',
            )}
          >
            <ClassBadge name={item.class_name} />
            <span aria-hidden className="h-3.5 overflow-hidden rounded-sm bg-muted">
              <span
                className="block h-full rounded-sm"
                style={{
                  width: `${Math.min(item.probability, 1) * 100}%`,
                  backgroundColor: classColor(item.class_name),
                }}
              />
            </span>
            <span className="text-right tabular-nums">{formatPercent(item.probability)}</span>
          </li>
        ))}
      </ul>
    </ResultSection>
  )
}
