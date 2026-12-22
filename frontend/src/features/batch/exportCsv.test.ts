import { afterEach, describe, expect, test, vi } from 'vitest'
import { CLASS_NAMES } from '@/lib/classColors'
import { downloadCsv, resultsFileName, toResultsCsv } from './exportCsv'
import type { BatchRow } from './types'

const probabilities = CLASS_NAMES.map((_, i) => (i === 3 ? 0.91 : 0.01))

function row(n: number, truth: BatchRow['true_class']): BatchRow {
  return { row: n, pred_class: 'DDoS', confidence: 0.91, true_class: truth, probabilities, features: [] }
}

const PROB_HEADER = CLASS_NAMES.map((name) => `prob_${name}`).join(',')
const PROB_CELLS = probabilities.join(',')

afterEach(() => vi.restoreAllMocks())

describe('toResultsCsv', () => {
  test('writes label columns and 1-based row numbers for a labelled file', () => {
    const csv = toResultsCsv([row(0, 'DDoS'), row(4, 'Benign')], true)

    expect(csv).toBe(
      `#,pred_class,confidence,true_class,correct,${PROB_HEADER}\n` +
        `1,DDoS,0.91,DDoS,true,${PROB_CELLS}\n` +
        `5,DDoS,0.91,Benign,false,${PROB_CELLS}\n`,
    )
  })

  test('omits label columns for an unlabelled file', () => {
    expect(toResultsCsv([row(0, null)], false)).toBe(
      `#,pred_class,confidence,${PROB_HEADER}\n1,DDoS,0.91,${PROB_CELLS}\n`,
    )
  })

  test('writes only the header when there is no row', () => {
    expect(toResultsCsv([], false)).toBe(`#,pred_class,confidence,${PROB_HEADER}\n`)
  })
})

describe('resultsFileName', () => {
  test.each([
    ['flows.csv', 'flows_results.csv'],
    ['a.b.CSV', 'a.b_results.csv'],
    ['flows', 'flows_results.csv'],
  ])('%s → %s', (input, expected) => {
    expect(resultsFileName(input)).toBe(expected)
  })
})

describe('downloadCsv', () => {
  test('clicks a temporary link with the file name and releases the object URL', () => {
    const create = vi.fn(() => 'blob:results')
    const revoke = vi.fn()
    Object.assign(URL, { createObjectURL: create, revokeObjectURL: revoke })
    const clicked: string[] = []
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
      clicked.push(`${this.download} ${this.getAttribute('href')}`)
    })

    downloadCsv('x_results.csv', 'a,b\n')

    expect(clicked).toEqual(['x_results.csv blob:results'])
    expect(revoke).toHaveBeenCalledWith('blob:results')
  })
})
