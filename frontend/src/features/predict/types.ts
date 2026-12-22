import type { components } from '@/types/api'

type Schemas = components['schemas']

export type RawFlowFeatures = Schemas['RawFlowFeatures']
export type FeatureName = keyof RawFlowFeatures
export type FeatureInfo = Schemas['FeatureInfo']
export type MetaResponse = Schemas['MetaResponse']
export type SampleResponse = Schemas['SampleResponse']
export type PredictRequest = Schemas['PredictRequest']
export type PredictResponse = Schemas['PredictResponse']
export type ShapExplanation = Schemas['ShapExplanation']
export type ClassProbability = Schemas['ClassProbability']
export type NumericRange = Schemas['NumericRange']
export type TransformInfo = Schemas['TransformInfo']
export type CodeValue = Schemas['CodeValue']

/** Giá trị người dùng đang gõ: luôn là chuỗi để giữ nguyên ô trống / đang nhập dở. */
export type FormValues = Readonly<Record<string, string>>

/** Thông tin mẫu test đã nạp vào form (nhãn thật chỉ có khi chưa sửa tay). */
export interface SampleOrigin {
  readonly rowId: number
  readonly trueClass: SampleResponse['true_class']
  readonly flowCount: number
}

export type FormOrigin =
  | { readonly kind: 'manual' }
  | { readonly kind: 'sample'; readonly sample: SampleOrigin; readonly edited: boolean }
