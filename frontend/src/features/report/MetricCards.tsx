import { MetricStrip, type Metric } from '@/components/MetricStrip'
import { formatScore } from './score'
import type { ReportResponse } from './types'

/** Chỉ số trên tập test: macro-F1 trung bình qua các seed là con số chính, rồi tới các số đối chiếu. */
export function MetricCards({ report }: { readonly report: ReportResponse }) {
  const { headline, seeds } = report
  const deployed = seeds.find((item) => item.deployed)
  const metrics: readonly Metric[] = [
    {
      label: 'Macro-F1',
      value: formatScore(headline.macro_f1.mean),
      hints: [
        `± ${formatScore(headline.macro_f1.std)} qua ${headline.n_seeds} seed`,
        `luôn đoán lớp đông nhất: ${formatScore(headline.majority_macro_f1)}`,
      ],
      primary: true,
    },
    {
      label: 'Macro-recall',
      value: formatScore(headline.macro_recall.mean),
      hints: [`± ${formatScore(headline.macro_recall.std)} qua ${headline.n_seeds} seed`],
    },
    ...(deployed
      ? [
          {
            label: 'Macro-F1 của model đang chạy',
            value: formatScore(deployed.test_macro_f1),
            hints: [`seed ${deployed.seed}, một trong ${headline.n_seeds} lần huấn luyện`],
          },
        ]
      : []),
    { label: 'Số đặc trưng', value: String(headline.n_features), hints: ['Trường NetFlow đưa vào model'] },
  ]
  return <MetricStrip label="Chỉ số mô hình" metrics={metrics} columns="grid-cols-[1.45fr_1fr_1.35fr_1fr]" />
}
