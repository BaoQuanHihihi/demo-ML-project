import { ClassBadge } from '@/components/ClassBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatNumber } from '@/features/predict/format'
import { CLASS_NAMES, classColor } from '@/lib/classColors'
import type { BatchResponse } from './types'

const BAR_AREA_REM = 10

/** Cột số dòng theo lớp dự đoán (chỉ lớp có ít nhất một dòng, theo thứ tự lớp). */
export function ClassDistribution({ distribution }: { readonly distribution: BatchResponse['class_distribution'] }) {
  const entries = CLASS_NAMES.flatMap((name) => {
    const count = distribution[name] ?? 0
    return count > 0 ? [{ name, count }] : []
  })
  const max = Math.max(...entries.map((entry) => entry.count), 1)

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Phân bố lớp dự đoán</CardTitle>
      </CardHeader>
      <CardContent>
        <ul aria-label="Số dòng theo lớp dự đoán" className="flex items-end gap-3">
          {entries.map(({ name, count }) => (
            <li key={name} className="flex min-w-0 flex-1 flex-col items-center gap-1 text-sm">
              <span className="tabular-nums">{formatNumber(count)}</span>
              <span
                aria-hidden
                className="w-full rounded-t-sm"
                style={{ height: `${Math.max((count / max) * BAR_AREA_REM, 0.125)}rem`, backgroundColor: classColor(name) }}
              />
              <ClassBadge name={name} />
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
