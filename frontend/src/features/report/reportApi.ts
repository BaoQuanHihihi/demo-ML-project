import { useQuery } from '@tanstack/react-query'
import { apiGet } from '@/lib/api'
import type { ReportResponse } from './types'

export function useReport() {
  return useQuery({
    queryKey: ['report'],
    queryFn: ({ signal }) => apiGet<ReportResponse>('/api/report', signal),
    staleTime: Infinity,
    retry: false,
  })
}
