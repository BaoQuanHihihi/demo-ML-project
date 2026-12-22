import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { CLASS_NAMES, classColor } from '@/lib/classColors'
import type { TimelineColumn } from './liveData'

const COLUMN = 10
const BAR = 8
const HEIGHT = 200
/** Trục đứng nhảy theo bội số này để không co giãn liên tục. */
const AXIS_STEP = 5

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

/** Cột chồng theo lớp dự đoán, mỗi cột một giây; chú giải màu là thẻ đếm theo lớp. SVG thuần cho nhẹ. */
export function Timeline({ columns }: { readonly columns: readonly TimelineColumn[] }) {
  const peak = Math.max(...columns.map((column) => column.total))
  const max = Math.max(Math.ceil(peak / AXIS_STEP), 1) * AXIS_STEP

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Luồng mỗi giây, 60 giây gần nhất</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-1">
        <span className="text-sm text-muted-foreground tabular-nums">{max} luồng/s</span>
        <svg
          role="img"
          aria-label="Số luồng mỗi giây theo lớp dự đoán, 60 giây gần nhất"
          viewBox={`0 0 ${columns.length * COLUMN} ${HEIGHT}`}
          preserveAspectRatio="none"
          className="h-32 w-full border-t border-b"
        >
          {columns.map((column, i) =>
            column.total > 0 ? <Column key={column.second} column={column} x={i * COLUMN} max={max} /> : null,
          )}
        </svg>
        <div className="flex justify-between text-sm text-muted-foreground">
          <span>60 giây trước</span>
          <span>mới nhất</span>
        </div>
      </CardContent>
    </Card>
  )
}
