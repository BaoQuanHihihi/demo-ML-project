import { describe, expect, test } from 'vitest'
import { codeText, formatNumber, formatPercent, formatSigned } from './format'

describe('formatNumber', () => {
  test('groups integers with thousands separators', () => {
    expect(formatNumber(1234567)).toBe('1,234,567')
  })

  test('keeps up to three decimals for non-integers', () => {
    expect(formatNumber(0.12345)).toBe('0.123')
  })
})

describe('formatPercent', () => {
  test('rounds to one decimal', () => {
    expect(formatPercent(0.9984)).toBe('99.8%')
  })

  test('shows <0.1% for tiny non-zero probabilities', () => {
    expect(formatPercent(0.00001)).toBe('<0.1%')
  })

  test('shows 0.0% for exactly zero', () => {
    expect(formatPercent(0)).toBe('0.0%')
  })
})

describe('formatSigned', () => {
  test('prefixes positives with +', () => {
    expect(formatSigned(2.104)).toBe('+2.10')
  })

  test('uses the real minus sign for negatives', () => {
    expect(formatSigned(-0.354)).toBe('\u22120.35')
  })

  test('has no sign when the rounded value is zero', () => {
    expect(formatSigned(-0.0001)).toBe('0.00')
  })
})

describe('codeText', () => {
  test('joins code and label with a middle dot', () => {
    expect(codeText(22, 'SYN|RST|ACK')).toBe('22 · SYN|RST|ACK')
  })

  test('shows only the number when there is no label (nDPI values)', () => {
    expect(codeText(7.178, null)).toBe('7.178')
  })
})
