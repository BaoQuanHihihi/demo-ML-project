import { describe, expect, test } from 'vitest'
import { cellShade, MAX_SHADE_PERCENT, matrixTotal, normalizeRows } from './matrix'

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

test('cell shade grows with the share but stays light enough for dark text', () => {
  expect(cellShade(0)).toBe(0)
  expect(cellShade(0.5)).toBeCloseTo(MAX_SHADE_PERCENT / 2)
  expect(cellShade(1)).toBe(MAX_SHADE_PERCENT)
  expect(cellShade(1.5)).toBe(MAX_SHADE_PERCENT)
})
