import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatSigned } from '@/features/predict/format'
import { formatMeanStd } from './score'
import type { ReportResponse } from './types'

const TITLE = 'Macro-F1 theo model và số đặc trưng'
const DELTA_DIGITS = 4

/** Bốn model của ML-project-20261, mỗi model ở đủ đặc trưng và ở nhóm đặc trưng SHAP xếp đầu. */
export function CompareTable({ report }: { readonly report: ReportResponse }) {
  const { comparison, headline } = report
  const nFull = headline.n_features
  const nTop = comparison.top_features.length
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{TITLE}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <table aria-label={TITLE} className="w-full text-base tabular-nums">
          <thead>
            <tr className="border-b text-left text-muted-foreground">
              <th scope="col" className="py-2 font-medium">Model</th>
              <th scope="col" className="py-2 text-right font-medium">{nFull} đặc trưng</th>
              <th scope="col" className="py-2 text-right font-medium">Top-{nTop}</th>
              <th scope="col" className="py-2 text-right font-medium">{`Δ (${nTop} − ${nFull})`}</th>
            </tr>
          </thead>
          <tbody>
            {comparison.rows.map((row) => (
              <tr key={row.model} className="border-b last:border-0">
                <th scope="row" className="py-2 text-left font-medium">{row.model}</th>
                <td className="py-2 text-right">{formatMeanStd(row.full)}</td>
                <td className="py-2 text-right">{formatMeanStd(row.top)}</td>
                <td className="py-2 text-right">{formatSigned(row.top.mean - row.full.mean, DELTA_DIGITS)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="text-sm text-muted-foreground">
          Tập test, trung bình ± độ lệch chuẩn qua {headline.n_seeds} seed. Top-{nTop} là các đặc trưng SHAP xếp đầu:{' '}
          {comparison.top_features.join(', ')}.
        </p>
      </CardContent>
    </Card>
  )
}
