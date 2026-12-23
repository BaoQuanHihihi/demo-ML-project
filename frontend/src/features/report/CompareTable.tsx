import { DataTable } from '@/components/DataTable'
import { SectionCard } from '@/components/SectionCard'
import { formatSigned } from '@/features/predict/format'
import { formatMeanStd } from './score'
import type { ReportResponse } from './types'

const TITLE = 'Macro-F1 khi bỏ bớt đặc trưng'
const DELTA_DIGITS = 4

/** Logistic regression ở đủ đặc trưng và ở nhóm 8 đặc trưng ML-project-20261 chọn chung cho mọi model. */
export function CompareTable({ report }: { readonly report: ReportResponse }) {
  const { comparison, headline } = report
  const nFull = headline.n_features
  const nTop = comparison.top_features.length
  return (
    <SectionCard
      title={TITLE}
      note={`Tập test, trung bình qua ${headline.n_seeds} seed. Top-${nTop} là bộ đặc trưng ML-project-20261 chọn theo một mô hình cây, không phải theo Logistic regression: ${comparison.top_features.join(', ')}.`}
    >
      <DataTable
        label={TITLE}
        head={
          <>
            <th scope="col">Model</th>
            <th scope="col" className="text-right">{nFull} đặc trưng</th>
            <th scope="col" className="text-right">Top-{nTop}</th>
            <th scope="col" className="text-right">{`Δ (${nTop} − ${nFull})`}</th>
          </>
        }
      >
        {comparison.rows.map((row) => (
          <tr key={row.model}>
            <th scope="row" className="py-2 text-left font-medium">{row.model}</th>
            <td className="py-2 text-right">{formatMeanStd(row.full)}</td>
            <td className="py-2 text-right">{formatMeanStd(row.top)}</td>
            <td className="py-2 text-right">{formatSigned(row.top.mean - row.full.mean, DELTA_DIGITS)}</td>
          </tr>
        ))}
      </DataTable>
    </SectionCard>
  )
}
