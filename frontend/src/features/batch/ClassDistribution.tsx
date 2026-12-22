import { ClassBadge } from '@/components/ClassBadge'
import { SectionCard } from '@/components/SectionCard'
import { formatNumber } from '@/features/predict/format'
import { CLASS_NAMES, classColor } from '@/lib/classColors'
import type { BatchResponse } from './types'

/** Cột ngang số dòng theo lớp dự đoán (chỉ lớp có ít nhất một dòng, theo thứ tự lớp), như biểu đồ xác suất của F1. */
export function ClassDistribution({ distribution }: { readonly distribution: BatchResponse['class_distribution'] }) {
  const entries = CLASS_NAMES.flatMap((name) => {
    const count = distribution[name] ?? 0
    return count > 0 ? [{ name, count }] : []
  })
  const max = Math.max(...entries.map((entry) => entry.count), 1)

  return (
    <SectionCard title="Phân bố lớp dự đoán">
      <ul aria-label="Số dòng theo lớp dự đoán" className="flex flex-col gap-0.5">
        {entries.map(({ name, count }) => (
          <li key={name} className="grid grid-cols-[8rem_1fr_4.5rem] items-center gap-3 text-base leading-6">
            <ClassBadge name={name} />
            <span aria-hidden className="h-3.5 overflow-hidden rounded-sm bg-muted">
              <span
                className="block h-full min-w-0.5 rounded-r-sm"
                style={{ width: `${(count / max) * 100}%`, backgroundColor: classColor(name) }}
              />
            </span>
            <span className="text-right tabular-nums">{formatNumber(count)}</span>
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
