import { CLASS_NAMES, type ClassName } from '@/lib/classColors'
import { createRingBuffer } from './ringBuffer'
import type { FlowEvent, LiveFlow } from './types'

export const WINDOW_SECONDS = 60
export const MAX_RATE = 50
export const MAX_ALERTS = 50
const TIMELINE_CAPACITY = WINDOW_SECONDS * MAX_RATE

export interface Totals {
  readonly total: number
  /** Số luồng dự đoán khác Benign. */
  readonly alerts: number
  readonly correct: number
  readonly byClass: Readonly<Record<ClassName, number>>
}

export interface TimelineColumn {
  /** Giây Unix. */
  readonly second: number
  /** Số luồng theo thứ tự `CLASS_NAMES`. */
  readonly counts: readonly number[]
  readonly total: number
}

export interface LiveData {
  readonly totals: Totals
  /** Mới nhất trước, tối đa `MAX_ALERTS`. */
  readonly alerts: readonly LiveFlow[]
  /** `WINDOW_SECONDS` cột, kết thúc ở giây của luồng mới nhất. */
  readonly timeline: readonly TimelineColumn[]
}

interface Point {
  readonly second: number
  readonly classIndex: number
}

const emptyByClass = () => Object.fromEntries(CLASS_NAMES.map((name) => [name, 0])) as Record<ClassName, number>

const EMPTY_TOTALS: Totals = { total: 0, alerts: 0, correct: 0, byClass: emptyByClass() }

export const EMPTY_LIVE_DATA: LiveData = { totals: EMPTY_TOTALS, alerts: [], timeline: toTimeline([]) }

function addTotals(totals: Totals, flows: readonly FlowEvent[]): Totals {
  const byClass = { ...totals.byClass }
  let { alerts, correct } = totals
  for (const flow of flows) {
    byClass[flow.pred_class] += 1
    if (flow.is_attack) alerts += 1
    if (flow.pred_class === flow.true_class) correct += 1
  }
  return { total: totals.total + flows.length, alerts, correct, byClass }
}

function toTimeline(points: readonly Point[]): TimelineColumn[] {
  const end = points.at(-1)?.second ?? 0
  const start = end - WINDOW_SECONDS + 1
  const counts = Array.from({ length: WINDOW_SECONDS }, () => CLASS_NAMES.map(() => 0))
  for (const { second, classIndex } of points) {
    if (second >= start && second <= end) counts[second - start][classIndex] += 1
  }
  return counts.map((column, i) => ({
    second: start + i,
    counts: column,
    total: column.reduce((sum, n) => sum + n, 0),
  }))
}

/** Giữ cửa sổ dữ liệu cố định; mỗi lần `add` trả một ảnh chụp mới, ảnh cũ không đổi. */
export function createFlowStore() {
  const ring = createRingBuffer<Point>(TIMELINE_CAPACITY)
  let data = EMPTY_LIVE_DATA
  let nextId = 0

  return {
    /** Số luồng đã nhận kể từ lần xóa gần nhất. */
    total: () => data.totals.total,
    add(flows: readonly FlowEvent[]): LiveData {
      const numbered = flows.map((flow) => ({ ...flow, id: nextId++ }))
      for (const flow of numbered) {
        const second = Math.floor(Date.parse(flow.ts) / 1000)
        ring.push({ second, classIndex: CLASS_NAMES.indexOf(flow.pred_class) })
      }
      const newAlerts = numbered.filter((flow) => flow.is_attack).reverse()
      data = {
        totals: addTotals(data.totals, numbered),
        alerts: [...newAlerts, ...data.alerts].slice(0, MAX_ALERTS),
        timeline: toTimeline(ring.toArray()),
      }
      return data
    },
    clear(): LiveData {
      ring.clear()
      data = EMPTY_LIVE_DATA
      return data
    },
  }
}
