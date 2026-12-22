import { expect, test } from 'vitest'
import { formatMeanStd, formatScore } from './score'

test('formatScore keeps four decimals', () => {
  expect(formatScore(0.7682015)).toBe('0.7682')
  expect(formatScore(1)).toBe('1.0000')
})

test('formatMeanStd joins mean and standard deviation', () => {
  expect(formatMeanStd({ mean: 0.7682015, std: 0.0020089 })).toBe('0.7682 ± 0.0020')
})
