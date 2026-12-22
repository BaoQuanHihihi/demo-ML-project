import { CartesianGrid, ErrorBar, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatScore } from './score'
import type { ReportResponse } from './types'

const CHART_HEIGHT = 320
const LINE_COLOR = '#0072b2'

/** Macro-F1 trên validation khi chỉ giữ k đặc trưng SHAP xếp đầu; thanh dọc là độ lệch chuẩn qua các seed. */
export function KCurve({ report }: { readonly report: ReportResponse }) {
  const topK = report.comparison.top_features.length
  const data = report.k_curve.map(({ k, macro_f1 }) => ({ k, mean: macro_f1.mean, std: macro_f1.std }))
  const ticks = data.map((point) => point.k)
  const spokenPoints = data.map((point) => `k = ${point.k}: ${formatScore(point.mean)}`).join(', ')
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Macro-F1 khi giữ k đặc trưng quan trọng nhất</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-2">
        <div role="img" aria-label={`Macro-F1 theo số đặc trưng k trên tập validation, đánh dấu k = ${topK}. ${spokenPoints}`}>
          <ResponsiveContainer width="100%" height={CHART_HEIGHT} minWidth={0}>
            <LineChart data={data} margin={{ top: 24, right: 16, bottom: 16, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="k" type="number" domain={['dataMin', 'dataMax']} ticks={ticks} allowDecimals={false}
                label={{ value: 'Số đặc trưng k', position: 'insideBottom', offset: -8 }} />
              <YAxis domain={['auto', 'auto']} tickFormatter={(value: number) => value.toFixed(2)} width={48} />
              <Tooltip formatter={(value) => formatScore(Number(value))} labelFormatter={(k) => `k = ${k}`} />
              <ReferenceLine x={topK} stroke="#888" strokeDasharray="4 4"
                label={{ value: `k = ${topK}`, position: 'top' }} />
              <Line type="linear" dataKey="mean" name="Macro-F1 (val)" stroke={LINE_COLOR} strokeWidth={2}
                isAnimationActive={false}>
                <ErrorBar dataKey="std" stroke={LINE_COLOR} width={4} />
              </Line>
            </LineChart>
          </ResponsiveContainer>
        </div>
        <p className="text-sm text-muted-foreground">
          Số liệu trên tập validation, không phải tập test, và tính từ một lần huấn luyện LightGBM trước đó (
          <code>{report.meta.sources.k_curve}</code>), nên khác chỉ số ở đầu trang.
        </p>
      </CardContent>
    </Card>
  )
}
