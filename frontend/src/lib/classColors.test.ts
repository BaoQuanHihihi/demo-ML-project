import { describe, expect, test } from 'vitest'
import { CLASS_COLORS, CLASS_NAMES } from './classColors'

describe('classColors', () => {
  test('defines exactly 10 classes with a distinct hex color each', () => {
    const colors = CLASS_NAMES.map((name) => CLASS_COLORS[name])

    expect(CLASS_NAMES).toHaveLength(10)
    expect(new Set(colors).size).toBe(10)
    for (const color of colors) expect(color).toMatch(/^#[0-9a-f]{6}$/i)
  })
})
