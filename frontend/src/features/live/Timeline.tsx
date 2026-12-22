import { CLASS_NAMES, classColor } from '@/lib/classColors'
import { cn } from '@/lib/utils'
import type { TimelineColumn } from './liveData'
import type { FlowStream } from './useFlowStream'

const COLUMN = 10
const BAR = 8
const HEIGHT = 200
/** Trục đứng nhảy theo bội số này để không co giãn liên tục. */
const AXIS_STEP = 5
const TIME_TICKS = ['60 giây trước', '45', '30', '15', 'mới nhất'] as const

const STATUS_TEXT: Partial<Record<FlowStream['status'], string>> = {
  connecting: 'Đang kết nối…',
  reconnecting: 'Mất kết nối, đang thử lại…',
}

const TIME = new Intl.DateTimeFormat('en-GB', { timeStyle: 'medium' })

function tooltip({ second, counts, total }: TimelineColumn): string {
  const parts = CLASS_NAMES.flatMap((name, i) => (counts[i] > 0 ? [`${name} ${counts[i]}`] : []))
  return `${TIME.format(second * 1000)} — ${total} luồng: ${parts.join(', ')}`
}

/** Các đoạn từ đáy lên: mỗi đoạn nằm ngay trên tổng của những lớp đứng trước. */
function segments(counts: readonly number[], max: number) {
  return counts.flatMap((count, i) => {
    if (count === 0) return []
    const upTo = counts.slice(0, i + 1).reduce((sum, n) => sum + n, 0)
    return [{ name: CLASS_NAMES[i], y: HEIGHT - (upTo / max) * HEIGHT, height: (count / max) * HEIGHT }]
  })
}

function Column({ column, x, max }: { readonly column: TimelineColumn; readonly x: number; readonly max: number }) {
  return (
    <g>
      <title>{tooltip(column)}</title>
      {segments(column.counts, max).map(({ name, y, height }) => (
        <rect
          key={name}
          x={x}
          y={y}
          width={BAR}
          height={height}
          fill={classColor(name)}
          stroke="var(--card)"
          strokeWidth={1}
          vectorEffect="non-scaling-stroke"
        />
      ))}
    </g>
  )
}

/** Vạch mức: đỉnh, giữa, đáy. Nhãn nằm ngoài SVG vì SVG bị kéo giãn theo khung. */
function AxisLabels({ max }: { readonly max: number }) {
  return (
    <div aria-hidden className="flex w-8 flex-col justify-between text-right text-sm leading-none text-muted-foreground tabular-nums">
      <span>{max}</span>
      <span>{Number.isInteger(max / 2) && max / 2}</span>
      <span>0</span>
    </div>
  )
}

interface TimelineProps {
  readonly columns: readonly TimelineColumn[]
  readonly status: FlowStream['status']
}

/** Cột chồng theo lớp dự đoán, mỗi cột một giây; chú giải màu là phần đếm theo lớp. SVG thuần cho nhẹ. */
export function Timeline({ columns, status }: TimelineProps) {
  const peak = Math.max(...columns.map((column) => column.total))
  const max = Math.max(Math.ceil(peak / AXIS_STEP), 1) * AXIS_STEP
  const waiting = peak === 0 && status === 'idle'

  return (
    <section className="flex min-h-48 flex-1 flex-col gap-3 px-3.5 py-3">
      <div className="flex items-baseline justify-between gap-4">
        <h2 className="text-lg font-medium">Luồng mỗi giây, 60 giây gần nhất</h2>
        <p role="status" className={cn('text-base text-muted-foreground', status === 'reconnecting' && 'text-warning')}>
          {STATUS_TEXT[status]}
        </p>
      </div>
      <div className="flex min-h-0 flex-1 gap-2">
        <AxisLabels max={max} />
        <div className="relative min-w-0 flex-1">
          <div aria-hidden className="absolute inset-0 flex flex-col justify-between *:border-t">
            <div />
            <div />
            <div className="border-input" />
          </div>
          <svg
            role="img"
            aria-label="Số luồng mỗi giây theo lớp dự đoán, 60 giây gần nhất"
            viewBox={`0 0 ${columns.length * COLUMN} ${HEIGHT}`}
            preserveAspectRatio="none"
            className="absolute inset-0 size-full"
          >
            {columns.map((column, i) =>
              column.total > 0 ? <Column key={column.second} column={column} x={i * COLUMN} max={max} /> : null,
            )}
          </svg>
          {waiting && (
            <p className="absolute inset-0 grid place-items-center text-base text-muted-foreground">
              <span className="bg-card px-3 py-1">
                Chưa có luồng nào. Bấm <strong className="font-semibold text-foreground">Bắt đầu</strong> để phát lại tập test.
              </span>
            </p>
          )}
        </div>
      </div>
      <div className="flex justify-between pl-10 text-sm leading-none text-muted-foreground tabular-nums">
        {TIME_TICKS.map((tick) => (
          <span key={tick}>{tick}</span>
        ))}
      </div>
    </section>
  )
}
