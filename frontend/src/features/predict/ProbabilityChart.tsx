import { ClassBadge } from '@/components/ClassBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { classColor } from '@/lib/classColors'
import { formatPercent } from './format'
import type { ClassProbability } from './types'

interface ProbabilityChartProps {
  readonly probabilities: readonly ClassProbability[]
  readonly predictedName: string
}

/** Cột ngang xác suất 10 lớp (thứ tự do server trả: giảm dần). */
export function ProbabilityChart({ probabilities, predictedName }: ProbabilityChartProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Xác suất 10 lớp</CardTitle>
      </CardHeader>
      <CardContent>
        <ul aria-label="Xác suất từng lớp" className="flex flex-col gap-0.5">
          {probabilities.map((item) => {
            const isPredicted = item.class_name === predictedName
            return (
              <li key={item.class_id} className="grid grid-cols-[8rem_1fr_4.5rem] items-center gap-3 text-base leading-6">
                <ClassBadge name={item.class_name} className={isPredicted ? 'font-semibold' : undefined} />
                <span aria-hidden className="h-3.5 rounded-sm bg-muted">
                  <span
                    className="block h-full rounded-sm"
                    style={{
                      width: `${Math.min(item.probability, 1) * 100}%`,
                      backgroundColor: classColor(item.class_name),
                    }}
                  />
                </span>
                <span className={`text-right tabular-nums ${isPredicted ? 'font-semibold' : ''}`}>
                  {formatPercent(item.probability)}
                </span>
              </li>
            )
          })}
        </ul>
      </CardContent>
    </Card>
  )
}
