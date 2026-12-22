import type { ClassName } from '@/lib/classColors'
import type { FormOrigin, FormValues, NumericRange, SampleResponse } from './types'

const FEATURES_PREFIX = 'features.'

export interface FormState {
  readonly values: FormValues
  readonly origin: FormOrigin
}

export type FormAction =
  | { readonly type: 'load-sample'; readonly sample: SampleResponse }
  | { readonly type: 'edit'; readonly name: string; readonly value: string }
  | { readonly type: 'clear'; readonly names: readonly string[] }

export function emptyFormState(names: readonly string[]): FormState {
  return {
    values: Object.fromEntries(names.map((name) => [name, ''])),
    origin: { kind: 'manual' },
  }
}

export function formReducer(state: FormState, action: FormAction): FormState {
  switch (action.type) {
    case 'load-sample': {
      const { sample } = action
      return {
        values: Object.fromEntries(
          Object.entries(sample.features).map(([name, value]) => [name, String(value)]),
        ),
        origin: {
          kind: 'sample',
          sample: {
            rowId: sample.row_id,
            trueClass: sample.true_class,
            flowCount: sample.flow_count,
          },
          edited: false,
        },
      }
    }
    case 'edit': {
      if (state.values[action.name] === action.value) return state
      const origin: FormOrigin =
        state.origin.kind === 'sample' ? { ...state.origin, edited: true } : state.origin
      return { values: { ...state.values, [action.name]: action.value }, origin }
    }
    case 'clear':
      return emptyFormState(action.names)
  }
}

export interface Payload {
  readonly features: Readonly<Record<string, number>>
  /** Lỗi cục bộ: chỉ cho text không thể biểu diễn thành số. Ô trống để server báo "thiếu". */
  readonly errors: Readonly<Record<string, string>>
}

export function buildPayload(values: FormValues): Payload {
  const features: Record<string, number> = {}
  const errors: Record<string, string> = {}
  for (const [name, raw] of Object.entries(values)) {
    const text = raw.trim()
    if (text === '') continue
    const parsed = Number(text)
    if (Number.isNaN(parsed)) {
      errors[name] = 'phải là số'
    } else if (!Number.isFinite(parsed)) {
      errors[name] = 'phải là số hữu hạn (không NaN/inf)'
    } else {
      features[name] = parsed
    }
  }
  return { features, errors }
}

function isDetail(item: unknown): item is { field: string; issue: string } {
  if (typeof item !== 'object' || item === null) return false
  const { field, issue } = item as Record<string, unknown>
  return typeof field === 'string' && typeof issue === 'string'
}

/** Đổi `error.details` của 422 thành `{tênĐặcTrưng: thông điệp}`; giữ thông điệp đầu tiên của mỗi trường. */
export function mapServerErrors(details: unknown): Record<string, string> {
  if (!Array.isArray(details)) return {}
  const result: Record<string, string> = {}
  for (const item of details) {
    if (!isDetail(item) || !item.field.startsWith(FEATURES_PREFIX)) continue
    const name = item.field.slice(FEATURES_PREFIX.length)
    if (!(name in result)) result[name] = item.issue
  }
  return result
}

export interface RangeWarning {
  readonly side: 'low' | 'high'
  readonly p1: number
  readonly p99: number
}

export function rangeWarning(text: string, range: NumericRange | null): RangeWarning | null {
  if (range === null || text.trim() === '') return null
  const value = Number(text)
  if (!Number.isFinite(value)) return null
  if (value < range.p1) return { side: 'low', p1: range.p1, p99: range.p99 }
  if (value > range.p99) return { side: 'high', p1: range.p1, p99: range.p99 }
  return null
}

export interface SampleQuery {
  readonly cls?: ClassName
  readonly misclassified?: boolean
}

export function buildSampleQuery({ cls, misclassified }: SampleQuery): string {
  const params = new URLSearchParams()
  if (cls) params.set('cls', cls)
  if (misclassified) params.set('misclassified', 'true')
  const query = params.toString()
  return query ? `/api/samples?${query}` : '/api/samples'
}
