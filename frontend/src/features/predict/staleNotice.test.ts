import { describe, expect, test } from 'vitest'
import { staleNotice } from './staleNotice'
import type { FormOrigin } from './types'

const sample = (rowId: number, edited = false): FormOrigin => ({
  kind: 'sample',
  sample: { rowId, trueClass: 'DDoS', flowCount: 1 },
  edited,
})
const MANUAL: FormOrigin = { kind: 'manual' }
const FEATURES = { IN_BYTES: 10, L7_PROTO: 7.178 }
const VALUES = { IN_BYTES: '10', L7_PROTO: '7.178' }

describe('staleNotice', () => {
  test('returns null while the form still holds the classified input', () => {
    expect(staleNotice({ origin: sample(1), features: FEATURES }, { origin: sample(1), values: VALUES })).toBeNull()
  })

  test('returns null once an edit is typed back to the classified value', () => {
    expect(
      staleNotice({ origin: sample(1), features: FEATURES }, { origin: sample(1, true), values: { ...VALUES, IN_BYTES: '10.0' } }),
    ).toBeNull()
  })

  test('names both samples when another one was loaded', () => {
    const form = { origin: sample(2), values: { ...VALUES, IN_BYTES: '99' } }
    expect(staleNotice({ origin: sample(1), features: FEATURES }, form)).toBe(
      'Kết quả của mẫu trước (#1), chưa phải mẫu #2.',
    )
  })

  test('is stale for another sample even when its 33 values are identical, since the true label may differ', () => {
    expect(staleNotice({ origin: sample(1), features: FEATURES }, { origin: sample(2), values: VALUES })).not.toBeNull()
  })

  test.each([
    ['manual input', MANUAL],
    ['an edited sample', sample(2, true)],
  ])('does not attribute the old result to a sample when it came from %s', (_, origin) => {
    const form = { origin: sample(2), values: { ...VALUES, IN_BYTES: '99' } }
    expect(staleNotice({ origin, features: FEATURES }, form)).toBe('Kết quả của dữ liệu trước, chưa phải mẫu #2.')
  })

  test.each([
    ['edited', { IN_BYTES: '11', L7_PROTO: '7.178' }],
    ['cleared', { IN_BYTES: '', L7_PROTO: '' }],
    ['not a number', { IN_BYTES: 'abc', L7_PROTO: '7.178' }],
  ])('says the form changed when a field is %s', (_, values) => {
    expect(staleNotice({ origin: sample(1), features: FEATURES }, { origin: MANUAL, values })).toBe(
      'Form đã thay đổi sau lần phân loại này.',
    )
  })
})
