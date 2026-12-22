import { expect, test } from 'vitest'
import { roundTicks } from './axis'

test('ticks fall on multiples of the step and enclose every value', () => {
  expect(roundTicks([0.5288, 0.7762, 0.7871], 0.1)).toEqual([0.5, 0.6, 0.7, 0.8])
})

test('a flat series still gets one step of room', () => {
  expect(roundTicks([0.7], 0.1)).toEqual([0.7, 0.8])
})
