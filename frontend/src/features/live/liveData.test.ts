import { describe, expect, test } from 'vitest'
import { CLASS_NAMES } from '@/lib/classColors'
import { makeFlow } from '@/test/liveFixtures'
import { createFlowStore, MAX_ALERTS, WINDOW_SECONDS } from './liveData'

const index = (name: (typeof CLASS_NAMES)[number]) => CLASS_NAMES.indexOf(name)

describe('createFlowStore', () => {
  test('counts flows, alerts, correct predictions and each predicted class', () => {
    const store = createFlowStore()

    store.add([makeFlow(1, 'DDoS'), makeFlow(2, 'Benign')])
    const { totals } = store.add([makeFlow(3, 'XSS', { truth: 'DDoS' })])

    expect(totals).toMatchObject({ total: 3, alerts: 2, correct: 2 })
    expect(totals.byClass).toMatchObject({ DDoS: 1, Benign: 1, XSS: 1, DoS: 0 })
  })

  test('lists only alerts, newest first, at most 50, with unique ids even when seq restarts', () => {
    const store = createFlowStore()
    store.add([makeFlow(1, 'Benign')])
    store.add(Array.from({ length: 80 }, (_, i) => makeFlow(i + 1, 'DDoS')))

    const { alerts } = store.add([makeFlow(1, 'XSS')])

    expect(alerts).toHaveLength(MAX_ALERTS)
    expect(alerts[0].pred_class).toBe('XSS')
    expect(alerts[1].seq).toBe(80)
    expect(new Set(alerts.map((alert) => alert.id)).size).toBe(MAX_ALERTS)
  })

  test('stacks flows per second per class over the last 60 seconds', () => {
    const store = createFlowStore()
    store.add([makeFlow(1, 'DDoS', { second: 0 })])

    const { timeline } = store.add([
      makeFlow(2, 'DDoS', { second: 10 }),
      makeFlow(3, 'XSS', { second: 10 }),
      makeFlow(4, 'DDoS', { second: WINDOW_SECONDS }),
    ])

    expect(timeline).toHaveLength(WINDOW_SECONDS)
    expect(timeline.at(-1)).toMatchObject({ total: 1 })
    const second10 = timeline[9]
    expect([second10.counts[index('DDoS')], second10.counts[index('XSS')], second10.total]).toEqual([1, 1, 2])
    expect(timeline.reduce((sum, column) => sum + column.total, 0)).toBe(3) // giây 0 đã ra khỏi cửa sổ
  })

  test('holds a full window at 50 flows/s, and no more', () => {
    const store = createFlowStore()
    const flows = Array.from({ length: 10_000 }, (_, i) => makeFlow(i + 1, 'DDoS', { second: Math.floor(i / 50) }))

    const { timeline, totals } = store.add(flows)

    expect(timeline.every((column) => column.total === 50)).toBe(true)
    expect(totals.total).toBe(10_000)
  })

  test('clear forgets everything', () => {
    const store = createFlowStore()
    store.add([makeFlow(1)])

    const cleared = store.clear()

    expect(cleared.totals.total).toBe(0)
    expect(cleared.alerts).toEqual([])
    expect(store.add([]).timeline.every((column) => column.total === 0)).toBe(true)
  })

  test('does not mutate a snapshot already handed out', () => {
    const store = createFlowStore()
    const first = store.add([makeFlow(1)])

    store.add([makeFlow(2)])

    expect(first.totals.total).toBe(1)
    expect(first.alerts).toHaveLength(1)
  })
})
