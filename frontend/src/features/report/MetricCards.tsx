import { MetricStrip, type Metric } from '@/components/MetricStrip'
import { formatScore, isConstant } from './score'
import type { MeanStd, ReportResponse } from './types'

function seedHint(score: MeanStd, nSeeds: number): string {
  return isConstant(score) ? `${nSeeds} seed cho cùng kết quả` : `± ${formatScore(score.std)} qua ${nSeeds} seed`
}

/** Chỉ số trên tập test: macro-F1 là con số chính, rồi tới các số đối chiếu. */
export function MetricCards({ report }: { readonly report: ReportResponse }) {
  const { headline, training } = report
  const metrics: readonly Metric[] = [
    {
      label: 'Macro-F1',
      value: formatScore(headline.macro_f1.mean),
      hints: [
        seedHint(headline.macro_f1, headline.n_seeds),
        `luôn đoán lớp đông nhất: ${formatScore(headline.majority_macro_f1)}`,
      ],
      primary: true,
    },
    {
      label: 'Macro-recall',
      value: formatScore(headline.macro_recall.mean),
      hints: [seedHint(headline.macro_recall, headline.n_seeds)],
    },
    {
      label: 'Macro-F1 trên validation',
      value: formatScore(training.val_macro_f1),
      hints: ['để đối chiếu với điểm trên tập test'],
    },
    { label: 'Số đặc trưng', value: String(headline.n_features), hints: ['Trường NetFlow đưa vào model'] },
  ]
  return <MetricStrip label="Chỉ số mô hình" metrics={metrics} columns="grid-cols-[1.45fr_1fr_1.35fr_1fr]" />
}
