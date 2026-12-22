import { expect, test } from 'vitest'
import { createRingBuffer } from './ringBuffer'

test('keeps items in insertion order while under capacity', () => {
  const ring = createRingBuffer<number>(3)
  ring.push(1)
  ring.push(2)

  expect(ring.toArray()).toEqual([1, 2])
  expect(ring.size).toBe(2)
})

test('overwrites the oldest item once full, never growing past capacity', () => {
  const ring = createRingBuffer<number>(3)
  for (let n = 1; n <= 10_000; n += 1) ring.push(n)

  expect(ring.toArray()).toEqual([9998, 9999, 10000])
  expect(ring.size).toBe(3)
})

test('clear empties the buffer and it can be filled again', () => {
  const ring = createRingBuffer<number>(2)
  ring.push(1)
  ring.push(2)
  ring.push(3)
  ring.clear()
  ring.push(4)

  expect(ring.toArray()).toEqual([4])
})

test.each([0, -1, 1.5])('rejects capacity %s', (capacity) => {
  expect(() => createRingBuffer(capacity)).toThrow(RangeError)
})
