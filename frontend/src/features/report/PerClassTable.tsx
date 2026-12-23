import { ClassBadge } from '@/components/ClassBadge'
import { DataTable } from '@/components/DataTable'
import { SectionCard } from '@/components/SectionCard'
import { formatNumber } from '@/features/predict/format'
import { cn } from '@/lib/utils'
import { formatScore, isConstant } from './score'
import type { MeanStd, PerClassMetrics, ReportResponse } from './types'

const TITLE = 'F1 và recall từng lớp'
const WEAK_F1 = 0.8
const RAREST_CLASS = 'Backdoor'

function ScoreCell({ score, flagWeak = false }: { readonly score: MeanStd; readonly flagWeak?: boolean }) {
  const weak = flagWeak && score.mean < WEAK_F1
  return (
    <td className={cn('py-2 text-right', weak && 'bg-warning-surface text-warning')}>
      <span className={cn(weak && 'font-semibold')}>{formatScore(score.mean)}</span>
      {!isConstant(score) && (
        <span className={cn('ml-1 text-sm', !weak && 'text-muted-foreground')}>± {formatScore(score.std)}</span>
      )}
      {weak && <span className="sr-only"> (dưới {WEAK_F1})</span>}
    </td>
  )
}

function Row({ item }: { readonly item: PerClassMetrics }) {
  return (
    <tr>
      <th scope="row" className="py-2 text-left font-medium"><ClassBadge name={item.class_name} /></th>
      <td className="py-2 text-right">{formatNumber(item.n_rows)}</td>
      <ScoreCell score={item.f1_full} flagWeak />
      <ScoreCell score={item.f1_top} flagWeak />
      <ScoreCell score={item.recall_full} />
      <ScoreCell score={item.recall_top} />
    </tr>
  )
}

/** F1 / recall từng lớp của Logistic regression ở đủ đặc trưng và top-k; F1 < 0.8 được tô cảnh báo. */
export function PerClassTable({ report }: { readonly report: ReportResponse }) {
  const full = `${report.headline.n_features}`
  const top = `top-${report.comparison.top_features.length}`
  const rarest = report.per_class.find((item) => item.class_name === RAREST_CLASS)
  const weakNote = `Trung bình qua ${report.headline.n_seeds} seed. Ô tô vàng: F1 < ${WEAK_F1}.`
  const rareNote = rarest
    ? ` ${rarest.class_name} chỉ có ${formatNumber(rarest.n_rows)} dòng trong tập test nên điểm của lớp này dao động mạnh.`
    : ''
  return (
    <SectionCard title={`${TITLE} (Logistic regression)`} note={weakNote + rareNote}>
      <DataTable
        label={TITLE}
        head={
          <>
            <th scope="col">Lớp</th>
            <th scope="col" className="text-right">Số dòng test</th>
            <th scope="col" className="text-right">F1 ({full})</th>
            <th scope="col" className="text-right">F1 ({top})</th>
            <th scope="col" className="text-right">Recall ({full})</th>
            <th scope="col" className="text-right">Recall ({top})</th>
          </>
        }
      >
        {report.per_class.map((item) => <Row key={item.class_id} item={item} />)}
      </DataTable>
    </SectionCard>
  )
}
