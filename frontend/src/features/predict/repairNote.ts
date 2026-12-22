import type { FormValues } from './types'
import { formatNumber } from './format'

// Trùng `backend/app/services/repair.py` (có test đối chiếu); server mới là nơi sửa thật.
const DURATION_WRAP_MS = 4_294_967
const MAX_FLOW_LIFETIME_MS = 120_000
const ICMP_PROTOCOLS: readonly number[] = [1, 58]

function numberIn(values: FormValues, name: string): number | null {
  const text = values[name]?.trim() ?? ''
  const value = Number(text)
  return text === '' || !Number.isFinite(value) ? null : value
}

/**
 * Ghi chú cho giá trị nProbe ghi sai sẽ được sửa trước khi vào model. Có ghi chú thì ô không cảnh báo "ngoài khoảng" hay
 * "chưa thấy ở train", vì hai cảnh báo đó so với giá trị đã sửa. Chỉ gồm hai phép sửa hay gặp nhất.
 */
export function repairNote(name: string, values: FormValues): string | undefined {
  const value = numberIn(values, name)
  if (value === null) return undefined
  if (name === 'FLOW_DURATION_MILLISECONDS') {
    const wrapped = value >= DURATION_WRAP_MS - MAX_FLOW_LIFETIME_MS && value <= DURATION_WRAP_MS
    return wrapped ? `nProbe ghi tràn số; sẽ được sửa thành ${formatNumber(DURATION_WRAP_MS - value)}.` : undefined
  }
  if (name === 'ICMP_TYPE') {
    const protocol = numberIn(values, 'PROTOCOL')
    const isGarbage = value !== 0 && protocol !== null && !ICMP_PROTOCOLS.includes(protocol)
    return isGarbage ? 'Luồng không phải ICMP; sẽ được đưa về 0.' : undefined
  }
  return undefined
}
