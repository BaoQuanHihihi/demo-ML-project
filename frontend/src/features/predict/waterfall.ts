import type { ShapExplanation } from './types'

export type WaterfallRowKind = 'bias' | 'feature' | 'others' | 'total'
export type WaterfallDirection = 'up' | 'down' | 'none'

export interface WaterfallRow {
  readonly kind: WaterfallRowKind
  readonly label: string
  /** Giá trị hiển thị: bias / đóng góp / raw score (đơn vị logit). */
  readonly amount: number
  /** Điểm đầu và cuối của thanh trên trục logit. */
  readonly start: number
  readonly end: number
  readonly direction: WaterfallDirection
}

export interface Waterfall {
  readonly rows: readonly WaterfallRow[]
  readonly rawScore: number
  readonly domain: { readonly min: number; readonly max: number }
  /** Đổi một giá trị logit thành vị trí 0..1 trên trục chung của các thanh. */
  readonly position: (logit: number) => number
}

function directionOf(amount: number): WaterfallDirection {
  if (amount > 0) return 'up'
  if (amount < 0) return 'down'
  return 'none'
}

/** Giá trị raw như người dùng nhập; kèm `→ giá trị model thấy` chỉ khi tiền xử lý đã đổi nó. */
function formatFeatureValue(item: ShapExplanation['top'][number]): string {
  return item.processed_value === item.value ? String(item.value) : `${item.value} → ${item.processed_value}`
}

/**
 * Dựng dữ liệu waterfall: bias → top đặc trưng → "đặc trưng khác" → raw score.
 * Mỗi thanh đóng góp nối từ tổng chạy của thanh trước; thanh bias và raw score bắt đầu từ 0.
 */
export function buildWaterfall(explanation: ShapExplanation, totalFeatures: number): Waterfall {
  const rows: WaterfallRow[] = [
    {
      kind: 'bias',
      label: 'Giá trị nền (bias)',
      amount: explanation.bias,
      start: 0,
      end: explanation.bias,
      direction: 'none',
    },
  ]

  let running = explanation.bias
  for (const item of explanation.top) {
    const start = running
    running = start + item.contribution
    rows.push({
      kind: 'feature',
      label: `${item.feature} = ${formatFeatureValue(item)}`,
      amount: item.contribution,
      start,
      end: running,
      direction: directionOf(item.contribution),
    })
  }

  const remaining = totalFeatures - explanation.top.length
  if (remaining > 0) {
    const start = running
    running = start + explanation.others_contribution
    rows.push({
      kind: 'others',
      label: `${remaining} đặc trưng khác`,
      amount: explanation.others_contribution,
      start,
      end: running,
      direction: directionOf(explanation.others_contribution),
    })
  }

  rows.push({
    kind: 'total',
    label: 'Raw score',
    amount: explanation.raw_score,
    start: 0,
    end: explanation.raw_score,
    direction: 'none',
  })

  const edges = rows.flatMap((row) => [row.start, row.end])
  const min = Math.min(0, ...edges)
  const max = Math.max(0, ...edges)
  const span = max - min || 1

  return {
    rows,
    rawScore: explanation.raw_score,
    domain: { min, max },
    position: (logit) => (logit - min) / span,
  }
}
