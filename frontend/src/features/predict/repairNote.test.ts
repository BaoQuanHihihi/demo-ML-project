import { describe, expect, test } from 'vitest'
import { repairNote } from './repairNote'

describe('repairNote', () => {
  test.each([
    ['4294405', 'nProbe ghi tràn số; sẽ được sửa thành 562.'],
    ['4174967', 'nProbe ghi tràn số; sẽ được sửa thành 120,000.'],
    ['4294967', 'nProbe ghi tràn số; sẽ được sửa thành 0.'],
  ])('says what a wrapped flow duration %s becomes', (value, note) => {
    expect(repairNote('FLOW_DURATION_MILLISECONDS', { FLOW_DURATION_MILLISECONDS: value })).toBe(note)
  })

  test.each(['4174966', '4294968', '562', '', 'abc'])('says nothing about the duration %j', (value) => {
    expect(repairNote('FLOW_DURATION_MILLISECONDS', { FLOW_DURATION_MILLISECONDS: value })).toBeUndefined()
  })

  test('says ICMP_TYPE is dropped when the flow is not ICMP', () => {
    expect(repairNote('ICMP_TYPE', { ICMP_TYPE: '25674', PROTOCOL: '6' })).toBe(
      'Luồng không phải ICMP; sẽ được đưa về 0.',
    )
  })

  test.each([
    { ICMP_TYPE: '2048', PROTOCOL: '1' },
    { ICMP_TYPE: '2048', PROTOCOL: '58' },
    { ICMP_TYPE: '0', PROTOCOL: '6' },
    { ICMP_TYPE: '2048', PROTOCOL: '' },
    { ICMP_TYPE: '', PROTOCOL: '6' },
  ])('says nothing for %j', (values) => {
    expect(repairNote('ICMP_TYPE', values)).toBeUndefined()
  })

  test('says nothing about other fields', () => {
    expect(repairNote('IN_BYTES', { IN_BYTES: '4294405', PROTOCOL: '6' })).toBeUndefined()
  })
})
