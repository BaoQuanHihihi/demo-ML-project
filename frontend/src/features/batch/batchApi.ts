import { useMutation } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'
import type { BatchResponse } from './types'

/** Đầu vào duy nhất là CSV NetFlow gốc (raw): không có tham số định dạng. */
export function postBatch(file: File): Promise<BatchResponse> {
  const body = new FormData()
  body.append('file', file)
  return apiFetch<BatchResponse>('/api/batch', { method: 'POST', body })
}

export function useBatchRun() {
  return useMutation({ mutationFn: postBatch })
}
