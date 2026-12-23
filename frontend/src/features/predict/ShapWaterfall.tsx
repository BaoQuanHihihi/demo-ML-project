import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { classColor, type ClassName } from '@/lib/classColors'
import { cn } from '@/lib/utils'
import { BreakableName } from './BreakableName'
import { formatPercent, formatSigned } from './format'
import { ResultSection } from './ResultSection'
import type { ClassProbability, ShapExplanation } from './types'
import { buildWaterfall, type WaterfallRow } from './waterfall'

const NEGATIVE_COLOR = '#9ca3af'
const NEUTRAL_COLOR = '#4b5563'
const MIN_BAR_PERCENT = 0.6

interface ShapWaterfallProps {
  readonly explanation: ShapExplanation
  readonly totalFeatures: number
  /** Dùng để sắp các lựa chọn lớp theo xác suất giảm dần. */
  readonly probabilities: readonly ClassProbability[]
  readonly trueClass: ClassName | null
  readonly pending: boolean
  readonly onSelectClass: (name: ClassName) => void
}

function barColor(row: WaterfallRow, className: ClassName): string {
  if (row.kind === 'bias') return NEUTRAL_COLOR
  if (row.kind === 'total') return classColor(className)
  return row.direction === 'down' ? NEGATIVE_COLOR : classColor(className)
}

function amountText(row: WaterfallRow): string {
  return row.kind === 'feature' || row.kind === 'others' ? formatSigned(row.amount) : row.amount.toFixed(2)
}

/** Ô màu mẫu: chữ giữ màu thường, vì vài màu lớp quá nhạt để tô chữ. */
function Swatch({ color }: { readonly color: string }) {
  return <span aria-hidden className="inline-block size-3 rounded-[2px] align-[-1px]" style={{ backgroundColor: color }} />
}

interface WaterfallRowViewProps {
  readonly row: WaterfallRow
  readonly className: ClassName
  readonly position: (logit: number) => number
}

function WaterfallRowView({ row, className, position }: WaterfallRowViewProps) {
  const from = position(Math.min(row.start, row.end)) * 100
  const to = position(Math.max(row.start, row.end)) * 100
  const width = Math.max(to - from, MIN_BAR_PERCENT)
  const strong = row.kind === 'bias' || row.kind === 'total'

  return (
    <li className="grid grid-cols-[15.5rem_1fr_3.25rem] items-center gap-3 text-sm">
      <span className={cn('font-mono text-[13px] leading-tight', strong && 'font-sans text-base font-semibold')}>
        <BreakableName text={row.label} />
      </span>
      <span aria-hidden className="relative h-5 rounded-sm bg-muted/60">
        <span
          className="absolute inset-y-0 rounded-sm"
          style={{ left: `${from}%`, width: `${width}%`, backgroundColor: barColor(row, className) }}
        />
        <span className="absolute inset-y-0 w-px bg-foreground/50" style={{ left: `${position(0) * 100}%` }} />
      </span>
      <span className={cn('text-right tabular-nums', strong && 'text-base font-semibold')}>{amountText(row)}</span>
    </li>
  )
}

export function ShapWaterfall({
  explanation,
  totalFeatures,
  probabilities,
  trueClass,
  pending,
  onSelectClass,
}: ShapWaterfallProps) {
  const waterfall = buildWaterfall(explanation, totalFeatures)
  const explained = explanation.class_name
  const suggestTrue = trueClass !== null && trueClass !== explained

  return (
    <div aria-busy={pending} className={cn(pending && 'opacity-60 transition-opacity')}>
      <ResultSection title="Vì sao? (SHAP, đơn vị logit)">
        <div className="flex flex-wrap items-center gap-3">
          <Label htmlFor="explain-class" className="text-base">
            Giải thích cho lớp
          </Label>
          <Select value={explained} onValueChange={(value) => onSelectClass(value as ClassName)}>
            <SelectTrigger id="explain-class" className="w-[12.5rem] text-base" disabled={pending}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {probabilities.map((item) => (
                <SelectItem key={item.class_id} value={item.class_name}>
                  {item.class_name} · {formatPercent(item.probability)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {suggestTrue && (
            <Button variant="outline" size="sm" disabled={pending} onClick={() => onSelectClass(trueClass)}>
              Xem lớp thật ({trueClass})
            </Button>
          )}
        </div>
        <p className="text-sm text-muted-foreground">
          Đơn vị <strong>logit</strong> (điểm tuyến tính của Logistic regression, chưa qua softmax): raw score = bias + Σ đóng góp,
          mỗi đóng góp = hệ số × giá trị đã lấy log1p và chuẩn hóa.
          Thanh <Swatch color={classColor(explained)} /> màu lớp đẩy về lớp {explained}, thanh{' '}
          <Swatch color={NEGATIVE_COLOR} /> xám đẩy ra xa (dấu + / − ghi rõ bên phải).
        </p>
        <ul aria-label={`Đóng góp SHAP cho lớp ${explained}`} className="flex flex-col gap-1.5">
          {waterfall.rows.map((row, index) => (
            <WaterfallRowView
              key={`${row.kind}-${index}`}
              row={row}
              className={explained}
              position={waterfall.position}
            />
          ))}
        </ul>
      </ResultSection>
    </div>
  )
}
