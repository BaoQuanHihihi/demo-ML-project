import { describe, expect, test } from 'vitest'
import { matrixTotal, normalizeRows } from './matrix'

describe('normalizeRows', () => {
  test('divides each cell by its row sum so every non-empty row sums to 1', () => {
    const result = normalizeRows([
      [8, 2],
      [1, 3],
    ])

    expect(result).toEqual([
      [0.8, 0.2],
      [0.25, 0.75],
    ])
  })

  test('keeps an all-zero row as zeros instead of NaN', () => {
    expect(normalizeRows([[0, 0], [1, 1]])).toEqual([[0, 0], [0.5, 0.5]])
  })

  test('does not mutate the input', () => {
    const input = [[1, 1]]

    normalizeRows(input)

    expect(input).toEqual([[1, 1]])
  })

  test('returns an empty matrix for empty input', () => {
    expect(normalizeRows([])).toEqual([])
  })
})

describe('matrixTotal', () => {
  test('sums all cells', () => {
    expect(matrixTotal([[1, 2], [3, 4]])).toBe(10)
  })
})
