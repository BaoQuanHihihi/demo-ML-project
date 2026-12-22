import { ClassBadge } from '@/components/ClassBadge'
import { formatNumber, formatPercent } from '@/features/predict/format'
import { CLASS_NAMES, classColor, type ClassName } from '@/lib/classColors'
import { cn } from '@/lib/utils'
import type { Totals } from './liveData'

function ClassRow({ name, count, share }: { readonly name: ClassName; readonly count: number; readonly share: number }) {
  return (
    <li className="flex flex-col gap-1">
      <ClassBadge name={name} className="gap-1.5 text-base" />
      <div aria-hidden className="h-1.5 overflow-hidden rounded-full bg-muted">
        <div className="h-full rounded-full" style={{ width: `${share * 100}%`, backgroundColor: classColor(name) }} />
      </div>
      <div className="flex items-baseline justify-between gap-1 leading-tight tabular-nums">
        <span className={cn('text-base font-semibold', count === 0 && 'font-normal text-muted-foreground')}>
          {formatNumber(count)}
        </span>
        <span className="text-sm text-muted-foreground">{formatPercent(share)}</span>
      </div>
    </li>
  )
}

/** Cột cuối rộng hơn cho vừa "Ransomware". Số luồng và tỷ trọng từng lớp, kiêm chú giải màu của timeline ngay phía trên. */
export function ClassCounters({ byClass, total }: { readonly byClass: Totals['byClass']; readonly total: number }) {
  return (
    <section className="flex flex-col gap-3 border-t px-3.5 pt-3 pb-4">
      <h2 className="text-lg font-medium">Đếm theo lớp dự đoán</h2>
      <ul aria-label="Số luồng theo lớp dự đoán" className="grid grid-cols-[repeat(4,minmax(0,1fr))_7.25rem] gap-x-3 gap-y-3">
        {CLASS_NAMES.map((name) => (
          <ClassRow key={name} name={name} count={byClass[name]} share={total === 0 ? 0 : byClass[name] / total} />
        ))}
      </ul>
    </section>
  )
}
