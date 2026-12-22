import type { FlowEvent } from '@/features/live/types'
import type { ClassName } from '@/lib/classColors'

const BASE_MS = Date.parse('2026-12-21T10:00:00.000Z')

/** Sự kiện `flow`; `second` là số giây tính từ mốc cố định. */
export function makeFlow(
  seq: number,
  pred: ClassName = 'DDoS',
  { truth = pred, second = 0 }: { truth?: ClassName; second?: number } = {},
): FlowEvent {
  return {
    seq,
    ts: new Date(BASE_MS + second * 1000).toISOString(),
    row_id: 1000 + seq,
    pred_class: pred,
    confidence: 0.9,
    true_class: truth,
    is_attack: pred !== 'Benign',
  }
}
