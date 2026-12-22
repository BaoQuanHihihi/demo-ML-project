import { DataTable } from '@/components/DataTable'
import { SectionCard } from '@/components/SectionCard'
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
    <SectionCard
      title={TITLE}
      note={`Tập test, trung bình ± độ lệch chuẩn qua ${headline.n_seeds} seed. Top-${nTop} là các đặc trưng SHAP xếp đầu: ${comparison.top_features.join(', ')}.`}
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
