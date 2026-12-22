import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { FakeEventSource } from '@/test/fakeEventSource'
import { makeFlow } from '@/test/liveFixtures'
import { FLUSH_MS, STALL_MS, useFlowStream } from './useFlowStream'

beforeEach(() => {
  FakeEventSource.instances = []
  vi.stubGlobal('EventSource', FakeEventSource)
  vi.useFakeTimers()
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const tick = () => act(() => vi.advanceTimersByTime(FLUSH_MS))

function startStream() {
  const view = renderHook(() => useFlowStream())
  act(() => view.result.current.start())
  act(() => FakeEventSource.last.open())
  return view
}

const emit = (...seqs: number[]) =>
  act(() => seqs.forEach((seq) => FakeEventSource.last.emit('flow', makeFlow(seq))))

test('opens nothing until started, then connects with mode and rate', () => {
  const { result } = renderHook(() => useFlowStream())
  expect(FakeEventSource.instances).toHaveLength(0)
  expect(result.current.status).toBe('idle')

  act(() => result.current.start())

  expect(FakeEventSource.last.url).toBe('/api/stream?mode=balanced&rate=5')
  expect(result.current.status).toBe('connecting')
  act(() => FakeEventSource.last.open())
  expect(result.current.status).toBe('live')
})

test('batches events and applies them once per flush interval', () => {
  let renders = 0
  const { result } = renderHook(() => {
    renders += 1
    return useFlowStream()
  })
  act(() => result.current.start())
  act(() => FakeEventSource.last.open())
  const before = renders

  for (let seq = 1; seq <= 12; seq += 1) emit(seq)

  expect(result.current.data.totals.total).toBe(0)
  expect(renders).toBe(before)
  tick()
  expect(result.current.data.totals.total).toBe(12)
  expect(renders).toBe(before + 1)
})

test('ignores heartbeats', () => {
  const { result } = startStream()

  act(() => FakeEventSource.last.emit('heartbeat', {}))
  tick()

  expect(result.current.data.totals.total).toBe(0)
})

test('pause closes the connection and keeps the data; start continues on a new one', () => {
  const { result } = startStream()
  emit(1, 2)
  tick()
  const first = FakeEventSource.last

  act(() => result.current.pause())

  expect(first.readyState).toBe(FakeEventSource.CLOSED)
  expect(result.current.status).toBe('paused')
  expect(result.current.data.totals.total).toBe(2)
  act(() => result.current.start())
  act(() => FakeEventSource.last.open())
  emit(1)
  tick()
  expect(FakeEventSource.instances).toHaveLength(2)
  expect(result.current.data.totals.total).toBe(3)
})

test('reset closes the connection and clears everything, dropping events not yet shown', () => {
  const { result } = startStream()
  emit(1)
  tick()
  emit(2)

  act(() => result.current.reset())
  tick()

  expect(FakeEventSource.last.readyState).toBe(FakeEventSource.CLOSED)
  expect(result.current.status).toBe('idle')
  expect(result.current.data.totals.total).toBe(0)
  expect(result.current.data.alerts).toEqual([])
})

test('changing the rate reconnects and keeps the counts', () => {
  const { result } = startStream()
  emit(1)
  tick()
  const first = FakeEventSource.last

  act(() => result.current.setRate(50))

  expect(first.readyState).toBe(FakeEventSource.CLOSED)
  expect(FakeEventSource.last.url).toBe('/api/stream?mode=balanced&rate=50')
  expect(result.current.data.totals.total).toBe(1)
})

test('changing the mode reconnects and restarts the counts, which are not comparable across modes', () => {
  const { result } = startStream()
  emit(1)
  tick()
  emit(2)

  act(() => result.current.setMode('traffic'))
  tick()

  expect(FakeEventSource.last.url).toBe('/api/stream?mode=traffic&rate=5')
  expect(FakeEventSource.instances).toHaveLength(2)
  expect(result.current.data.totals.total).toBe(0)
})

test('leaving the page closes the connection', () => {
  const { unmount } = startStream()

  unmount()

  expect(FakeEventSource.last.readyState).toBe(FakeEventSource.CLOSED)
  expect(vi.getTimerCount()).toBe(0)
})

test('shows that the browser is reconnecting, then recovers', () => {
  const { result } = startStream()

  act(() => FakeEventSource.last.fail(FakeEventSource.CONNECTING))
  expect(result.current.status).toBe('reconnecting')

  act(() => FakeEventSource.last.open())
  expect(result.current.status).toBe('live')
})

test('a connection the browser gives up on becomes an error that start can retry', () => {
  const { result } = startStream()

  act(() => FakeEventSource.last.fail(FakeEventSource.CLOSED))

  expect(result.current.status).toBe('error')
  act(() => result.current.start())
  expect(result.current.status).toBe('connecting')
  expect(FakeEventSource.instances).toHaveLength(2)
})

// Backend tắt giữa chừng mà proxy vẫn giữ kết nối: trình duyệt không báo lỗi nào.
test('a connection that goes silent is replaced, keeping the counts', () => {
  const { result } = startStream()
  emit(1)
  tick()
  const silent = FakeEventSource.last

  act(() => vi.advanceTimersByTime(STALL_MS))

  expect(silent.readyState).toBe(FakeEventSource.CLOSED)
  expect(FakeEventSource.instances).toHaveLength(2)
  expect(result.current.status).toBe('reconnecting')
  expect(result.current.data.totals.total).toBe(1)
  act(() => FakeEventSource.last.open())
  expect(result.current.status).toBe('live')
})

test('a stream that keeps delivering is left alone', () => {
  startStream()

  for (let seq = 1; seq <= 10; seq += 1) {
    act(() => vi.advanceTimersByTime(1000))
    emit(seq)
  }

  expect(FakeEventSource.instances).toHaveLength(1)
})

test('a paused stream is not reconnected', () => {
  const { result } = startStream()
  act(() => result.current.pause())

  act(() => vi.advanceTimersByTime(STALL_MS * 3))

  expect(FakeEventSource.instances).toHaveLength(1)
})

function startSeeded(seed = '7') {
  const view = renderHook(() => useFlowStream())
  act(() => view.result.current.setSeed(seed))
  act(() => view.result.current.start())
  act(() => FakeEventSource.last.open())
  return view
}

const lastUrl = () => FakeEventSource.last.url

test('a seed is sent to the stream, from the start of its sequence', () => {
  startSeeded()

  expect(lastUrl()).toBe('/api/stream?mode=balanced&rate=5&seed=7')
})

// Cùng seed → kết nối mới phát lại từ đầu, nên phải bỏ qua các luồng đã đếm.
test('with a seed, resuming or changing the rate continues the sequence', () => {
  const { result } = startSeeded()
  emit(1, 2, 3)
  tick()
  emit(4) // chưa kịp hiện thì bị bỏ, nên phải được phát lại

  act(() => result.current.pause())
  act(() => result.current.start())
  expect(lastUrl()).toBe('/api/stream?mode=balanced&rate=5&seed=7&skip=3')

  act(() => result.current.setRate(50))
  expect(lastUrl()).toBe('/api/stream?mode=balanced&rate=50&seed=7&skip=3')
})

test('reset and a new mode or seed restart the sequence', () => {
  const { result } = startSeeded()
  emit(1)
  tick()

  act(() => result.current.setMode('traffic'))
  expect(lastUrl()).toBe('/api/stream?mode=traffic&rate=5&seed=7')

  act(() => result.current.pause())
  act(() => result.current.setSeed('8'))
  expect(result.current.data.totals.total).toBe(0)
  act(() => result.current.start())
  expect(lastUrl()).toBe('/api/stream?mode=traffic&rate=5&seed=8')

  act(() => FakeEventSource.last.open())
  emit(1)
  tick()
  act(() => result.current.reset())
  act(() => result.current.start())
  expect(result.current.seed).toBe('8')
  expect(lastUrl()).toBe('/api/stream?mode=traffic&rate=5&seed=8')
})

test('without a seed, resuming does not ask to skip anything', () => {
  const { result } = startStream()
  emit(1)
  tick()

  act(() => result.current.pause())
  act(() => result.current.start())

  expect(lastUrl()).toBe('/api/stream?mode=balanced&rate=5')
})

test('a silent seeded connection is replaced by one that continues', () => {
  startSeeded()
  emit(1, 2)
  tick()

  act(() => vi.advanceTimersByTime(STALL_MS))

  expect(lastUrl()).toBe('/api/stream?mode=balanced&rate=5&seed=7&skip=2')
})

// Trình duyệt tự nối lại bằng URL cũ, tức là phát lại từ chỗ cũ → phải tự mở kết nối mới.
test('the browser is not left to reconnect a seeded stream with its old address', () => {
  const { result } = startSeeded()
  emit(1, 2)
  tick()
  const dropped = FakeEventSource.last

  act(() => dropped.fail(FakeEventSource.CONNECTING))

  expect(dropped.readyState).toBe(FakeEventSource.CLOSED)
  expect(result.current.status).toBe('reconnecting')
  act(() => vi.advanceTimersByTime(STALL_MS))
  expect(FakeEventSource.instances).toHaveLength(2)
  expect(lastUrl()).toBe('/api/stream?mode=balanced&rate=5&seed=7&skip=2')
})
