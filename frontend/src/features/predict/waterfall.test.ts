import { describe, expect, test } from 'vitest'
import type { ShapExplanation } from './types'
import { buildWaterfall } from './waterfall'

const EXPLANATION: ShapExplanation = {
  class_name: 'DDoS',
  unit: 'logit',
  bias: -2,
  raw_score: 1.5,
  top: [
    { feature: 'TCP_WIN_MAX_IN', value: 0, processed_value: 0, contribution: 3 },
    { feature: 'CLIENT_TCP_FLAGS', value: 22, processed_value: 22, contribution: -1 },
  ],
  others_contribution: 1.5,
}

describe('buildWaterfall', () => {
  test('orders rows bias → top features → others → raw score', () => {
    const { rows } = buildWaterfall(EXPLANATION, 33)

    expect(rows.map((r) => r.kind)).toEqual(['bias', 'feature', 'feature', 'others', 'total'])
    expect(rows[1]).toMatchObject({ label: 'TCP_WIN_MAX_IN = 0' })
    expect(rows[2]).toMatchObject({ label: 'CLIENT_TCP_FLAGS = 22' })
  })

  test('shows the raw value, and the processed value after an arrow only when it differs', () => {
    const explanation: ShapExplanation = {
      ...EXPLANATION,
      top: [
        { feature: 'FLOW_DURATION_MILLISECONDS', value: 4294952, processed_value: 15, contribution: 3 },
        { feature: 'ICMP_TYPE', value: 2048, processed_value: 0, contribution: -1 },
        { feature: 'IN_BYTES', value: 120, processed_value: 120, contribution: 0.5 },
      ],
    }

    const { rows } = buildWaterfall(explanation, 33)

    expect(rows.slice(1, 4).map((r) => r.label)).toEqual([
      'FLOW_DURATION_MILLISECONDS = 4294952 → 15',
      'ICMP_TYPE = 2048 → 0',
      'IN_BYTES = 120',
    ])
  })

  test('chains each bar from the running total of the previous one', () => {
    const { rows } = buildWaterfall(EXPLANATION, 33)

    expect(rows.map((r) => [r.start, r.end])).toEqual([
      [0, -2], // bias
      [-2, 1], // +3
      [1, 0], // −1
      [0, 1.5], // others +1.5
      [0, 1.5], // raw score
    ])
  })

  test('final running total equals the reported raw score (additivity)', () => {
    const { rows, rawScore } = buildWaterfall(EXPLANATION, 33)

    expect(rows[rows.length - 2].end).toBeCloseTo(rawScore, 9)
  })

  test('marks the sign of each contribution so colour is not the only channel', () => {
    const { rows } = buildWaterfall(EXPLANATION, 33)

    expect(rows.slice(1, 4).map((r) => r.direction)).toEqual(['up', 'down', 'up'])
  })

  test('domain covers 0 and every bar edge', () => {
    const { domain } = buildWaterfall(EXPLANATION, 33)

    expect(domain).toEqual({ min: -2, max: 1.5 })
  })

  test('domain always includes zero even when all values are positive', () => {
    const positive: ShapExplanation = { ...EXPLANATION, bias: 1, raw_score: 3, top: [], others_contribution: 2 }

    expect(buildWaterfall(positive, 33).domain).toEqual({ min: 0, max: 3 })
  })

  test('labels the remainder with how many features it aggregates', () => {
    const { rows } = buildWaterfall(EXPLANATION, 33)

    expect(rows[3].label).toBe('31 đặc trưng khác')
  })

  test('omits the others row when every feature is already listed', () => {
    const full: ShapExplanation = { ...EXPLANATION, raw_score: 0, others_contribution: 0 }

    const { rows } = buildWaterfall(full, 2)

    expect(rows.map((r) => r.kind)).toEqual(['bias', 'feature', 'feature', 'total'])
  })

  test('does not mutate the explanation', () => {
    const copy = structuredClone(EXPLANATION)

    buildWaterfall(EXPLANATION, 33)

    expect(EXPLANATION).toEqual(copy)
  })

  test('positions are fractions in [0,1] on the shared scale', () => {
    const { rows, position } = buildWaterfall(EXPLANATION, 33)

    expect(position(-2)).toBe(0)
    expect(position(1.5)).toBe(1)
    expect(position(0)).toBeCloseTo(2 / 3.5, 9)
    expect(rows).toHaveLength(5)
  })
})
