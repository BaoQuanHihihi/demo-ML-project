import { ClassBadge } from '@/components/ClassBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatNumber } from '@/features/predict/format'
import { CLASS_NAMES } from '@/lib/classColors'
import type { Totals } from './liveData'

export function ClassCounters({ byClass }: { readonly byClass: Totals['byClass'] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Đếm theo lớp dự đoán</CardTitle>
      </CardHeader>
      <CardContent>
        <ul aria-label="Số luồng theo lớp dự đoán" className="grid grid-cols-5 gap-x-6 gap-y-2">
          {CLASS_NAMES.map((name) => (
            <li key={name} className="flex items-center justify-between gap-2 text-base">
              <ClassBadge name={name} />
              <span className="font-semibold tabular-nums">{formatNumber(byClass[name])}</span>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  )
}
