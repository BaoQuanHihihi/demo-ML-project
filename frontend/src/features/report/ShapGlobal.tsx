import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { ReportResponse } from './types'

const SHAP_DIGITS = 3
const GAIN_DIGITS = 1
const ROW_GRID = 'grid grid-cols-[16rem_1fr_4rem_4rem] items-center gap-3 text-sm'

/** Hai thước đo độ quan trọng: mean |SHAP| (thanh) và tỉ lệ gain của chính model đang chạy (cột phải). */
export function ShapGlobal({ report }: { readonly report: ReportResponse }) {
  const items = [...report.shap_ranking].sort((a, b) => a.rank - b.rank)
  const max = items[0]?.mean_abs_shap ?? 1
  const gainByFeature = new Map(report.gain_importance.map((item) => [item.feature, item.gain_pct]))
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Độ quan trọng của {items.length} đặc trưng</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <div aria-hidden className={`${ROW_GRID} font-medium text-muted-foreground`}>
          <span>Đặc trưng</span>
          <span />
          <span className="text-right">|SHAP|</span>
          <span className="text-right">Gain</span>
        </div>
        <ul aria-label="mean |SHAP| từng đặc trưng" className="flex flex-col gap-0.5">
          {items.map((item) => (
            <li key={item.feature} className={`${ROW_GRID} leading-6`}>
              <span className="truncate font-mono">{item.feature}</span>
              <span aria-hidden className="h-3.5 rounded-sm bg-muted">
                <span
                  className="block h-full rounded-sm bg-primary"
                  style={{ width: `${(item.mean_abs_shap / max) * 100}%` }}
                />
              </span>
              <span className="text-right tabular-nums">
                <span className="sr-only">|SHAP| </span>
                {item.mean_abs_shap.toFixed(SHAP_DIGITS)}
              </span>
              <span className="text-right tabular-nums">
                <span className="sr-only">Gain </span>
                {(gainByFeature.get(item.feature) ?? 0).toFixed(GAIN_DIGITS)}%
              </span>
            </li>
          ))}
        </ul>
        <p className="text-sm text-muted-foreground">
          |SHAP|: trung bình trị tuyệt đối của TreeSHAP (đơn vị logit) trên mẫu tối đa 5.000 dòng mỗi lớp của tập train,
          tính từ một lần huấn luyện LightGBM trước đó (<code>{report.meta.sources.shap_ranking}</code>), không phải từ model đang chạy. Gain: phần giảm loss
          mà mỗi đặc trưng đóng góp trong model đang chạy.
        </p>
      </CardContent>
    </Card>
  )
}
