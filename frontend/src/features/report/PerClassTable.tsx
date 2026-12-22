import { ClassBadge } from '@/components/ClassBadge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatNumber } from '@/features/predict/format'
import { cn } from '@/lib/utils'
import { formatScore } from './score'
import type { MeanStd, PerClassMetrics, ReportResponse } from './types'

const TITLE = 'F1 và recall từng lớp'
const WEAK_F1 = 0.8
const RAREST_CLASS = 'Backdoor'

function ScoreCell({ score, flagWeak = false }: { readonly score: MeanStd; readonly flagWeak?: boolean }) {
  const weak = flagWeak && score.mean < WEAK_F1
  return (
    <td className={cn('py-2 text-right', weak && 'bg-amber-100 text-amber-900')}>
      <span className={cn(weak && 'font-semibold')}>{formatScore(score.mean)}</span>{' '}
      <span className={cn('text-sm', !weak && 'text-muted-foreground')}>± {formatScore(score.std)}</span>
      {weak && <span className="sr-only"> (dưới {WEAK_F1})</span>}
    </td>
  )
}

function Row({ item }: { readonly item: PerClassMetrics }) {
  return (
    <tr className="border-b last:border-0">
      <th scope="row" className="py-2 text-left font-medium"><ClassBadge name={item.class_name} /></th>
      <td className="py-2 text-right">{formatNumber(item.n_rows)}</td>
      <ScoreCell score={item.f1_full} flagWeak />
      <ScoreCell score={item.f1_top} flagWeak />
      <ScoreCell score={item.recall_full} />
      <ScoreCell score={item.recall_top} />
    </tr>
  )
}

/** F1 / recall từng lớp của LightGBM ở đủ đặc trưng và top-k; F1 < 0.8 được tô cảnh báo. */
export function PerClassTable({ report }: { readonly report: ReportResponse }) {
  const full = `${report.headline.n_features}`
  const top = `top-${report.comparison.top_features.length}`
  const rarest = report.per_class.find((item) => item.class_name === RAREST_CLASS)
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{TITLE} (LightGBM)</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <table aria-label={TITLE} className="w-full text-base tabular-nums">
          <thead>
            <tr className="border-b text-muted-foreground">
              <th scope="col" className="py-2 text-left font-medium">Lớp</th>
              <th scope="col" className="py-2 text-right font-medium">Số dòng test</th>
              <th scope="col" className="py-2 text-right font-medium">F1 ({full})</th>
              <th scope="col" className="py-2 text-right font-medium">F1 ({top})</th>
              <th scope="col" className="py-2 text-right font-medium">Recall ({full})</th>
              <th scope="col" className="py-2 text-right font-medium">Recall ({top})</th>
            </tr>
          </thead>
          <tbody>
            {report.per_class.map((item) => <Row key={item.class_id} item={item} />)}
          </tbody>
        </table>
        <p className="text-sm text-muted-foreground">
          Trung bình ± độ lệch chuẩn qua {report.headline.n_seeds} seed. Ô tô vàng: F1 &lt; {WEAK_F1}.
          {rarest &&
            ` ${rarest.class_name} chỉ có ${formatNumber(rarest.n_rows)} dòng trong tập test nên điểm của lớp này dao động mạnh.`}
        </p>
      </CardContent>
    </Card>
  )
}
