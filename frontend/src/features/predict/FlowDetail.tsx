import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import type { ClassName } from '@/lib/classColors'
import { postPredict } from './predictApi'
import { ProbabilityChart } from './ProbabilityChart'
import { ResultHeader } from './ResultHeader'
import { ShapWaterfall } from './ShapWaterfall'
import { TransformsPanel } from './TransformsPanel'
import type { PredictResponse } from './types'

interface FlowDetailProps {
  /** 33 giá trị raw của luồng; `undefined` khi còn đang tải. */
  readonly features: Readonly<Record<string, number>> | undefined
  /** Lỗi và cách tải lại dữ liệu cần để có `features`. */
  readonly sourceError: unknown
  readonly onRetrySource: () => void
  readonly trueClass: ClassName | null
  readonly verdict: (response: PredictResponse) => ReactNode
}

function usePrediction(features: FlowDetailProps['features'], explainClass: ClassName | null) {
  return useQuery({
    queryKey: ['flow-detail', features, explainClass],
    queryFn: () => postPredict({ features: features ?? {}, explainClass }),
    enabled: features !== undefined,
    placeholderData: keepPreviousData, // đổi lớp giải thích: giữ kết quả cũ trong lúc chờ
    retry: false,
  })
}

/** Kết quả đầy đủ như F1 (xác suất, sửa lỗi nProbe, SHAP) cho một luồng có sẵn: dòng CSV, cảnh báo giám sát. */
export function FlowDetail({ features, sourceError, onRetrySource, trueClass, verdict }: FlowDetailProps) {
  const [explainClass, setExplainClass] = useState<ClassName | null>(null)
  const prediction = usePrediction(features, explainClass)
  const response = prediction.data

  if (sourceError) return <ErrorAlert error={sourceError} onRetry={onRetrySource} />
  if (prediction.error) return <ErrorAlert error={prediction.error} onRetry={() => void prediction.refetch()} />
  if (!response) {
    return (
      <div role="status" aria-label="Đang phân loại" className="flex flex-col gap-4">
        <Skeleton className="h-36 w-full" />
        <Skeleton className="h-72 w-full" />
      </div>
    )
  }
  return (
    // Trải hết bề ngang hộp thoại (p-4) để vạch ngăn chạm mép, như thẻ kết quả ở trang Mẫu đơn lẻ.
    <div className="-mx-4 -mb-4 divide-y border-t text-base">
      <ResultHeader response={response} verdict={verdict(response)} />
      <ProbabilityChart probabilities={response.probabilities} predictedName={response.predicted.class_name} />
      <TransformsPanel transforms={response.transforms} />
      {response.explanation && (
        <ShapWaterfall
          explanation={response.explanation}
          totalFeatures={Object.keys(response.processed_features).length}
          probabilities={response.probabilities}
          trueClass={trueClass}
          pending={prediction.isFetching}
          onSelectClass={setExplainClass}
        />
      )}
    </div>
  )
}
