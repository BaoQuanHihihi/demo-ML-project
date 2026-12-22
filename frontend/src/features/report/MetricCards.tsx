import { Card, CardContent } from '@/components/ui/card'
import { formatScore } from './score'
import type { ReportResponse } from './types'

interface MetricCardProps {
  readonly label: string
  readonly value: string
  readonly hint: string
}

export function MetricCard({ label, value, hint }: MetricCardProps) {
  return (
    <Card>
      <CardContent className="flex flex-col gap-1">
        <span className="text-base text-muted-foreground">{label}</span>
        <span className="text-4xl font-semibold tabular-nums">{value}</span>
        <span className="text-sm text-muted-foreground">{hint}</span>
      </CardContent>
    </Card>
  )
}

/** Chỉ số chính trên tập test: trung bình qua các seed và điểm của đúng model đang chạy trong demo. */
export function MetricCards({ report }: { readonly report: ReportResponse }) {
  const { headline, seeds } = report
  const deployed = seeds.find((item) => item.deployed)
  return (
    <section aria-label="Chỉ số mô hình" className="grid grid-cols-4 gap-4">
      <MetricCard
        label="Macro-F1"
        value={formatScore(headline.macro_f1.mean)}
        hint={`± ${formatScore(headline.macro_f1.std)} qua ${headline.n_seeds} seed; luôn đoán lớp đông nhất: ${formatScore(headline.majority_macro_f1)}`}
      />
      <MetricCard
        label="Macro-recall"
        value={formatScore(headline.macro_recall.mean)}
        hint={`± ${formatScore(headline.macro_recall.std)} qua ${headline.n_seeds} seed`}
      />
      {deployed && (
        <MetricCard
          label="Macro-F1 của model đang chạy"
          value={formatScore(deployed.test_macro_f1)}
          hint={`seed ${deployed.seed}, một trong ${headline.n_seeds} lần huấn luyện`}
        />
      )}
      <MetricCard label="Số đặc trưng" value={String(headline.n_features)} hint="Trường NetFlow đưa vào model" />
    </section>
  )
}
