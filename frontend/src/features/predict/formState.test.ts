import { describe, expect, test } from 'vitest'
import {
  buildPayload,
  buildSampleQuery,
  emptyFormState,
  formReducer,
  mapServerErrors,
  rangeWarning,
} from './formState'
import type { RawFlowFeatures, SampleResponse } from './types'

const NAMES = ['L7_PROTO', 'IN_BYTES', 'OUT_BYTES']

const SAMPLE: SampleResponse = {
  row_id: 10423,
  true_class: 'DDoS',
  flow_count: 12,
  features: { L7_PROTO: 30, IN_BYTES: 1500, OUT_BYTES: 0 } as unknown as RawFlowFeatures,
}

describe('formReducer', () => {
  test('load-sample fills every value and records the sample as unedited', () => {
    const state = formReducer(emptyFormState(NAMES), { type: 'load-sample', sample: SAMPLE })

    expect(state.values).toEqual({ L7_PROTO: '30', IN_BYTES: '1500', OUT_BYTES: '0' })
    expect(state.origin).toEqual({
      kind: 'sample',
      sample: { rowId: 10423, trueClass: 'DDoS', flowCount: 12 },
      edited: false,
    })
  })

  test('load-sample keeps the raw decimal nDPI value of L7_PROTO as typed text', () => {
    const sample: SampleResponse = {
      ...SAMPLE,
      features: { PROTOCOL: 6, L7_PROTO: 7.178, IN_BYTES: 1500 } as unknown as RawFlowFeatures,
    }

    const state = formReducer(emptyFormState(['PROTOCOL', 'L7_PROTO', 'IN_BYTES']), { type: 'load-sample', sample })

    expect(state.values).toEqual({ PROTOCOL: '6', L7_PROTO: '7.178', IN_BYTES: '1500' })
  })

  test('editing a field after loading a sample marks it edited (drops the true label)', () => {
    const loaded = formReducer(emptyFormState(NAMES), { type: 'load-sample', sample: SAMPLE })

    const state = formReducer(loaded, { type: 'edit', name: 'IN_BYTES', value: '99' })

    expect(state.values.IN_BYTES).toBe('99')
    expect(state.origin).toMatchObject({ kind: 'sample', edited: true })
  })

  test('re-typing the same value does not count as an edit', () => {
    const loaded = formReducer(emptyFormState(NAMES), { type: 'load-sample', sample: SAMPLE })

    const state = formReducer(loaded, { type: 'edit', name: 'IN_BYTES', value: '1500' })

    expect(state).toBe(loaded)
  })

  test('editing a manual form stays manual', () => {
    const state = formReducer(emptyFormState(NAMES), { type: 'edit', name: 'IN_BYTES', value: '5' })

    expect(state.origin).toEqual({ kind: 'manual' })
  })

  test('never mutates the previous state', () => {
    const before = emptyFormState(NAMES)
    const snapshot = structuredClone(before)

    formReducer(before, { type: 'edit', name: 'IN_BYTES', value: '5' })

    expect(before).toEqual(snapshot)
  })

  test('clear resets to an empty manual form', () => {
    const loaded = formReducer(emptyFormState(NAMES), { type: 'load-sample', sample: SAMPLE })

    expect(formReducer(loaded, { type: 'clear', names: NAMES })).toEqual(emptyFormState(NAMES))
  })
})

describe('buildPayload', () => {
  test('parses numeric text and keeps integers/decimals as numbers', () => {
    const { features, errors } = buildPayload({ L7_PROTO: '30', IN_BYTES: ' 1.5e3 ', OUT_BYTES: '0.25' })

    expect(features).toEqual({ L7_PROTO: 30, IN_BYTES: 1500, OUT_BYTES: 0.25 })
    expect(errors).toEqual({})
  })

  test('omits empty fields so the server reports them as missing', () => {
    const { features, errors } = buildPayload({ L7_PROTO: '30', IN_BYTES: '   ' })

    expect(features).toEqual({ L7_PROTO: 30 })
    expect(errors).toEqual({})
  })

  test('flags text that is not a number', () => {
    const { errors } = buildPayload({ IN_BYTES: 'abc' })

    expect(errors).toEqual({ IN_BYTES: 'phải là số' })
  })

  test('flags non-finite numbers', () => {
    const { errors } = buildPayload({ IN_BYTES: 'Infinity' })

    expect(errors).toEqual({ IN_BYTES: 'phải là số hữu hạn (không NaN/inf)' })
  })
})

describe('mapServerErrors', () => {
  test('maps 422 details to field names without the features. prefix', () => {
    const details = [
      { field: 'features.IN_BYTES', issue: 'phải ≥ 0', value: -5 },
      { field: 'features.OUT_BYTES', issue: 'thiếu trường bắt buộc', value: null },
    ]

    expect(mapServerErrors(details)).toEqual({
      IN_BYTES: 'phải ≥ 0',
      OUT_BYTES: 'thiếu trường bắt buộc',
    })
  })

  test('keeps the first message when a field appears twice', () => {
    const details = [
      { field: 'features.IN_BYTES', issue: 'một', value: 1 },
      { field: 'features.IN_BYTES', issue: 'hai', value: 1 },
    ]

    expect(mapServerErrors(details)).toEqual({ IN_BYTES: 'một' })
  })

  test('ignores details that are not about a feature, and malformed input', () => {
    expect(mapServerErrors([{ field: 'top_k', issue: 'phải ≤ 33', value: 99 }])).toEqual({})
    expect(mapServerErrors(null)).toEqual({})
    expect(mapServerErrors('oops')).toEqual({})
    expect(mapServerErrors([{ nonsense: true }])).toEqual({})
  })
})

describe('rangeWarning', () => {
  const range = { min: 0, p1: 10, p50: 50, p99: 100, max: 1000 }

  test('is null inside p1–p99 (edges inclusive)', () => {
    expect(rangeWarning('10', range)).toBeNull()
    expect(rangeWarning('100', range)).toBeNull()
  })

  test('reports below p1 and above p99', () => {
    expect(rangeWarning('9', range)).toEqual({ side: 'low', p1: 10, p99: 100 })
    expect(rangeWarning('101', range)).toEqual({ side: 'high', p1: 10, p99: 100 })
  })

  test('is null for empty / unparseable text or when no range is known', () => {
    expect(rangeWarning('', range)).toBeNull()
    expect(rangeWarning('abc', range)).toBeNull()
    expect(rangeWarning('5', null)).toBeNull()
  })
})

describe('buildSampleQuery', () => {
  test('by class', () => {
    expect(buildSampleQuery({ cls: 'DDoS' })).toBe('/api/samples?cls=DDoS')
  })

  test('misclassified, optionally filtered by true class', () => {
    expect(buildSampleQuery({ misclassified: true })).toBe('/api/samples?misclassified=true')
    expect(buildSampleQuery({ cls: 'XSS', misclassified: true })).toBe(
      '/api/samples?cls=XSS&misclassified=true',
    )
  })

  test('random sample has no query string', () => {
    expect(buildSampleQuery({})).toBe('/api/samples')
  })
})
