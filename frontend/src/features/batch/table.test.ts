import { describe, expect, test } from 'vitest'
import { clampPage, filterRows, isWrong, paginate, PAGE_SIZE } from './table'
import type { BatchRow } from './types'

function row(n: number, pred: BatchRow['pred_class'], truth: BatchRow['true_class']): BatchRow {
  return { row: n, pred_class: pred, confidence: 0.9, true_class: truth, probabilities: [], features: [] }
}

const rows = [row(0, 'DDoS', 'DDoS'), row(1, 'Benign', 'DDoS'), row(2, 'XSS', null), row(3, 'DoS', 'DoS')]

describe('isWrong', () => {
  test('is true only when a label exists and differs from the prediction', () => {
    expect(rows.map(isWrong)).toEqual([false, true, false, false])
  })
})

describe('filterRows', () => {
  const ids = (filters: Parameters<typeof filterRows>[1]) => filterRows(rows, filters).map((r) => r.row)

  test('keeps every row when no filter is set', () => {
    expect(ids({ onlyWrong: false, predClass: null })).toEqual([0, 1, 2, 3])
  })

  test('keeps only misclassified rows', () => {
    expect(ids({ onlyWrong: true, predClass: null })).toEqual([1])
  })

  test('keeps only rows of the predicted class (not the true class)', () => {
    expect(ids({ onlyWrong: false, predClass: 'DDoS' })).toEqual([0])
  })

  test('combines the class filter with the wrong-only filter', () => {
    expect(ids({ onlyWrong: true, predClass: 'Benign' })).toEqual([1])
    expect(ids({ onlyWrong: true, predClass: 'DDoS' })).toEqual([])
  })

  test('does not mutate its input', () => {
    const copy = [...rows]
    filterRows(rows, { onlyWrong: true, predClass: 'Benign' })
    expect(rows).toEqual(copy)
  })
})

describe('paginate', () => {
  const many = Array.from({ length: 120 }, (_, i) => row(i, 'Benign', 'Benign'))

  test('uses 50 rows per page', () => {
    expect(PAGE_SIZE).toBe(50)
    const first = paginate(many, 0)
    expect(first.items).toHaveLength(50)
    expect(first).toMatchObject({ page: 0, pageCount: 3, total: 120, from: 1, to: 50 })
  })

  test('last page holds the remainder', () => {
    const last = paginate(many, 2)
    expect(last.items.map((r) => r.row)).toEqual(Array.from({ length: 20 }, (_, i) => 100 + i))
    expect(last).toMatchObject({ from: 101, to: 120 })
  })

  test('out-of-range page is clamped', () => {
    expect(paginate(many, 99).page).toBe(2)
    expect(paginate(many, -4).page).toBe(0)
  })

  test('empty list has one empty page', () => {
    expect(paginate([], 0)).toMatchObject({ items: [], page: 0, pageCount: 1, total: 0, from: 0, to: 0 })
  })

  test('exact multiple of the page size has no extra page', () => {
    expect(paginate(many.slice(0, 100), 0).pageCount).toBe(2)
  })
})

describe('clampPage', () => {
  test('keeps the page inside [0, pageCount - 1]', () => {
    expect(clampPage(5, 3)).toBe(2)
    expect(clampPage(-1, 3)).toBe(0)
    expect(clampPage(1, 3)).toBe(1)
  })
})
