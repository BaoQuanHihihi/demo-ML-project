import { useQuery } from '@tanstack/react-query'
import { apiGet } from '@/lib/api'
import type { components } from '@/types/api'

type HealthResponse = components['schemas']['HealthResponse']

const HEALTH_REFETCH_MS = 10_000

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => apiGet<HealthResponse>('/api/health', signal),
    refetchInterval: HEALTH_REFETCH_MS,
    retry: false,
  })
}
