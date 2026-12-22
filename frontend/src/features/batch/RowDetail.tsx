import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import { postPredict, useMeta } from '@/features/predict/predictApi'
import { ProbabilityChart } from '@/features/predict/ProbabilityChart'
import { LabelMatch, ResultHeader } from '@/features/predict/ResultHeader'
import { ShapWaterfall } from '@/features/predict/ShapWaterfall'
import { TransformsPanel } from '@/features/predict/TransformsPanel'
import type { ClassName } from '@/lib/classColors'
import type { BatchRow } from './types'

/** Gọi `/api/predict` cho một dòng; 33 giá trị của dòng được gắn tên theo thứ tự cột của `/api/meta`. */
function useRowPrediction(row: BatchRow, explainClass: ClassName | null) {
  const meta = useMeta()
  const names = meta.data?.features.map((feature) => feature.name)
  const prediction = useQuery({
    queryKey: ['batch-row', row.features, explainClass],
    queryFn: () => {
      const features = Object.fromEntries((names ?? []).map((name, i) => [name, row.features[i]]))
      return postPredict({ features, explainClass })
    },
    enabled: names !== undefined,
    placeholderData: keepPreviousData, // đổi lớp giải thích: giữ kết quả cũ trong lúc chờ
    retry: false,
  })
  const failed = meta.error ? meta : prediction
  return { prediction, error: failed.error, retry: () => void failed.refetch() }
}

function Verdict({ row }: { readonly row: BatchRow }) {
  if (row.true_class === null) {
    return <span className="text-muted-foreground">File không có nhãn thật để đối chiếu</span>
  }
  return <LabelMatch correct={row.true_class === row.pred_class} trueClass={row.true_class} />
}

export function RowDetail({ row }: { readonly row: BatchRow }) {
  const [explainClass, setExplainClass] = useState<ClassName | null>(null)
  const { prediction, error, retry } = useRowPrediction(row, explainClass)
  const response = prediction.data

  if (error) return <ErrorAlert error={error} onRetry={retry} />
  if (!response) {
    return (
      <div role="status" aria-label="Đang phân loại" className="flex flex-col gap-4">
        <Skeleton className="h-36 w-full" />
        <Skeleton className="h-72 w-full" />
      </div>
    )
  }
  return (
    <div className="flex flex-col gap-4 text-base">
      <ResultHeader response={response} verdict={<Verdict row={row} />} />
      <ProbabilityChart probabilities={response.probabilities} predictedName={response.predicted.class_name} />
      <TransformsPanel transforms={response.transforms} />
      {response.explanation && (
        <ShapWaterfall
          explanation={response.explanation}
          totalFeatures={Object.keys(response.processed_features).length}
          probabilities={response.probabilities}
          trueClass={row.true_class}
          pending={prediction.isFetching}
          onSelectClass={setExplainClass}
        />
      )}
    </div>
  )
}
