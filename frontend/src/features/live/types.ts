import type { components, operations } from '@/types/api'

export type FlowEvent = components['schemas']['FlowEvent']
export type StreamMode = NonNullable<NonNullable<operations['stream_api_stream_get']['parameters']['query']>['mode']>

/** Sự kiện kèm mã riêng của trình duyệt: `seq` đếm lại từ 1 sau mỗi lần nối lại nên không dùng làm khóa được. */
export type LiveFlow = FlowEvent & { readonly id: number }
