import { CartesianGrid, ErrorBar, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { SectionCard } from '@/components/SectionCard'
import { roundTicks } from '../axis'
import { formatScore } from '../score'
import type { LightGbmReport } from './types'

const CHART_HEIGHT = 320
const Y_STEP = 0.1
const LINE_COLOR = 'var(--primary)'
/** Chữ trên biểu đồ dùng token chữ phụ (đạt 4,5:1), không dùng màu xám mặc định của Recharts. */
const TEXT = { fill: 'var(--muted-foreground)', fontSize: 14 }
const AXIS_LINE = { stroke: 'var(--input)' }
const TOOLTIP_STYLE = {
  backgroundColor: 'var(--popover)',
  border: '1px solid var(--border)',
  borderRadius: 'var(--radius-md)',
  color: 'var(--popover-foreground)',
}

/** Macro-F1 trên validation khi chỉ giữ k đặc trưng SHAP xếp đầu; thanh dọc là độ lệch chuẩn qua các seed. */
export function KCurve({ report }: { readonly report: LightGbmReport }) {
  const topK = report.comparison.top_features.length
  const data = report.k_curve.map(({ k, macro_f1 }) => ({ k, mean: macro_f1.mean, std: macro_f1.std }))
  const ticks = data.map((point) => point.k)
  const yTicks = roundTicks(data.flatMap(({ mean, std }) => [mean - std, mean + std]), Y_STEP)
  const marked = data.find((point) => point.k === topK)
  const markLabel = marked ? `k = ${topK}: ${formatScore(marked.mean)}` : `k = ${topK}`
  const spokenPoints = data.map((point) => `k = ${point.k}: ${formatScore(point.mean)}`).join(', ')
  return (
    <SectionCard
      title="Macro-F1 khi giữ k đặc trưng quan trọng nhất"
      note={
        <>
          Số liệu trên tập validation, không phải tập test, và tính từ một lần huấn luyện LightGBM trước đó (
          <code>{report.meta.sources.k_curve}</code>), nên khác chỉ số ở đầu trang.
        </>
      }
    >
      <div role="img" aria-label={`Macro-F1 theo số đặc trưng k trên tập validation, đánh dấu k = ${topK}. ${spokenPoints}`}>
        <ResponsiveContainer width="100%" height={CHART_HEIGHT} minWidth={0}>
          <LineChart data={data} margin={{ top: 24, right: 16, bottom: 16, left: 0 }}>
            <CartesianGrid stroke="var(--border)" vertical={false} />
            <XAxis dataKey="k" type="number" domain={['dataMin', 'dataMax']} ticks={ticks} allowDecimals={false}
              tick={TEXT} axisLine={AXIS_LINE} tickLine={AXIS_LINE}
              label={{ value: 'Số đặc trưng k', position: 'insideBottom', offset: -8, ...TEXT }} />
            <YAxis domain={[yTicks[0], yTicks[yTicks.length - 1]]} ticks={yTicks} tick={TEXT} axisLine={false}
              tickLine={false} tickFormatter={(value: number) => value.toFixed(1)} width={40} />
            <Tooltip formatter={(value) => formatScore(Number(value))} labelFormatter={(k) => `k = ${k}`}
              contentStyle={TOOLTIP_STYLE} itemStyle={{ color: 'var(--popover-foreground)' }}
              cursor={{ stroke: 'var(--input)' }} />
            <ReferenceLine x={topK} stroke="var(--muted-foreground)" strokeDasharray="4 4"
              label={{ value: markLabel, position: 'top', ...TEXT, fill: 'var(--foreground)', fontWeight: 600 }} />
            <Line type="linear" dataKey="mean" name="Macro-F1 (val)" stroke={LINE_COLOR} strokeWidth={2}
              dot={{ r: 4, fill: 'var(--card)', strokeWidth: 2 }} isAnimationActive={false}>
              <ErrorBar dataKey="std" stroke={LINE_COLOR} width={4} />
            </Line>
          </LineChart>
        </ResponsiveContainer>
      </div>
    </SectionCard>
  )
}
