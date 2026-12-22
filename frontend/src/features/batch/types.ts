import type { components } from '@/types/api'

type Schemas = components['schemas']

export type BatchResponse = Schemas['BatchResponse']
export type BatchRow = Schemas['BatchRow']
export type BatchMetrics = Schemas['BatchMetrics']
export type RejectedRow = Schemas['RejectedRow']
