import { useQuery } from '@tanstack/react-query'
import { apiGet, apiPost } from '@/lib/api'
import { buildSampleQuery, type SampleQuery } from './formState'
import type { MetaResponse, PredictRequest, PredictResponse, RawFlowFeatures, SampleResponse } from './types'

const TOP_K = 8

export function useMeta() {
  return useQuery({
    queryKey: ['meta'],
    queryFn: ({ signal }) => apiGet<MetaResponse>('/api/meta', signal),
    staleTime: Infinity,
    retry: false,
  })
}

export function fetchSample(query: SampleQuery): Promise<SampleResponse> {
  return apiGet<SampleResponse>(buildSampleQuery(query))
}

/** Đúng dòng test có `row_id` này (vd một cảnh báo của trang Giám sát). */
export function fetchTestRow(rowId: number, signal?: AbortSignal): Promise<SampleResponse> {
  return apiGet<SampleResponse>(`/api/samples/${rowId}`, signal)
}

export interface PredictVariables {
  readonly features: Readonly<Record<string, number>>
  readonly explainClass: PredictRequest['explain_class']
}

export function postPredict({ features, explainClass }: PredictVariables): Promise<PredictResponse> {
  const body: PredictRequest = {
    // Thiếu trường thì server trả 422 nêu đúng tên trường — không chặn ở client.
    features: features as unknown as RawFlowFeatures,
    explain: true,
    explain_class: explainClass ?? null,
    top_k: TOP_K,
  }
  return apiPost<PredictResponse>('/api/predict', body)
}
