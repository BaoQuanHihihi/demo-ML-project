import { expect, test } from 'vitest'
import { describeDetails, missingColumns } from './errorDetails'

test('turns rejected-row details into 1-based line numbers', () => {
  expect(describeDetails([{ row: 0, reason: 'IN_BYTES không phải số' }])).toEqual(['Dòng 1: IN_BYTES không phải số'])
})

test('turns field details into "field: issue"', () => {
  expect(describeDetails([{ field: 'IN_BYTES', issue: 'thiếu cột' }])).toEqual(['IN_BYTES: thiếu cột'])
})

test('ignores unknown shapes and non-arrays', () => {
  expect(describeDetails([1, null, { foo: 'bar' }])).toEqual([])
  expect(describeDetails(null)).toEqual([])
  expect(describeDetails('x')).toEqual([])
})

test('caps the list at 20 lines', () => {
  const many = Array.from({ length: 30 }, (_, i) => ({ row: i, reason: 'x' }))
  expect(describeDetails(many)).toHaveLength(20)
})

test('missingColumns picks the names of "thiếu cột" details, in order', () => {
  const details = [
    { field: 'IN_BYTES', issue: 'thiếu cột' },
    { row: 1, reason: 'x' },
    { field: 'PROTOCOL', issue: 'thiếu cột' },
    { field: 'name', issue: 'khác' },
  ]

  expect(missingColumns(details)).toEqual(['IN_BYTES', 'PROTOCOL'])
})

test('missingColumns is empty for non-arrays and unrelated details', () => {
  expect(missingColumns(null)).toEqual([])
  expect(missingColumns([{ row: 0, reason: 'x' }])).toEqual([])
})

test('describeDetails leaves out missing-column details so they are not listed twice', () => {
  const details = [
    { field: 'IN_BYTES', issue: 'thiếu cột' },
    { row: 0, reason: 'IN_BYTES không phải số' },
  ]

  expect(describeDetails(details, { skipMissingColumns: true })).toEqual(['Dòng 1: IN_BYTES không phải số'])
})
