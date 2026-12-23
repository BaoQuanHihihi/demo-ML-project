import { ClassBadge } from '@/components/ClassBadge'
import { SectionCard } from '@/components/SectionCard'
import { formatNumber, formatSigned } from '@/features/predict/format'
import type { ReportResponse } from './types'

const SHAP_DIGITS = 3
const ROW_GRID = 'grid grid-cols-[18rem_1fr_4rem_13rem] items-center gap-3 px-4'

/** Độ quan trọng của chính model đang chạy: mean |SHAP| (thanh) và lớp có hệ số lớn nhất (cột phải). */
export function ShapGlobal({ report }: { readonly report: ReportResponse }) {
  const items = [...report.shap_ranking].sort((a, b) => a.rank - b.rank)
  const max = items[0]?.mean_abs_shap ?? 1
  return (
    <SectionCard
      title={`Độ quan trọng của ${items.length} đặc trưng`}
      note={
        <>
          |SHAP|: trung bình trị tuyệt đối của đóng góp (đơn vị logit) trên {formatNumber(report.meta.n_train_rows)} dòng
          train, mỗi lớp trọng số như nhau. Hệ số mạnh nhất: lớp có |hệ số| lớn nhất với đặc trưng đó; dấu + là giá trị
          càng cao càng nghiêng về lớp này, dấu − là càng xa. Các đặc trưng tương quan mạnh (như số gói và số byte) chia
          nhau hệ số, nên đọc từng hệ số riêng lẻ cần thận trọng.
        </>
      }
    >
      <div className="-mx-(--card-spacing) flex flex-col gap-1 text-base">
        <div aria-hidden className={`${ROW_GRID} border-y bg-muted py-2 text-sm font-medium text-muted-foreground`}>
          <span>Đặc trưng</span>
          <span />
          <span className="text-right">|SHAP|</span>
          <span className="pl-4">Hệ số mạnh nhất</span>
        </div>
        <ul aria-label="mean |SHAP| từng đặc trưng" className="flex flex-col gap-0.5">
          {items.map((item) => (
            <li key={item.feature} className={`${ROW_GRID} leading-6`}>
              <span className="truncate font-mono text-[0.9375rem]">{item.feature}</span>
              <span aria-hidden className="h-3.5 overflow-hidden rounded-sm bg-muted">
                <span
                  className="block h-full rounded-r-sm bg-primary"
                  style={{ width: `${(item.mean_abs_shap / max) * 100}%` }}
                />
              </span>
              <span className="text-right tabular-nums">
                <span className="sr-only">|SHAP| </span>
                {item.mean_abs_shap.toFixed(SHAP_DIGITS)}
              </span>
              <span className="flex items-center justify-between pl-4 tabular-nums">
                <span className="sr-only">Hệ số mạnh nhất </span>
                <ClassBadge name={item.top_class} />
                <span>{formatSigned(item.top_coefficient)}</span>
              </span>
            </li>
          ))}
        </ul>
      </div>
    </SectionCard>
  )
}
