import { ErrorAlert } from '@/components/ErrorAlert'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { FlowForm } from '@/features/predict/FlowForm'
import { ProbabilityChart } from '@/features/predict/ProbabilityChart'
import { OriginVerdict, ResultHeader } from '@/features/predict/ResultHeader'
import { SamplePicker } from '@/features/predict/SamplePicker'
import { ShapWaterfall } from '@/features/predict/ShapWaterfall'
import { TransformsPanel } from '@/features/predict/TransformsPanel'
import { useMeta } from '@/features/predict/predictApi'
import type { MetaResponse } from '@/features/predict/types'
import { usePredictSession } from '@/features/predict/usePredictSession'

function FormSkeleton() {
  return (
    <div aria-label="Đang tải biểu mẫu" className="flex flex-col gap-4">
      <Skeleton className="h-36 w-full" />
      <Skeleton className="h-[34rem] w-full" />
    </div>
  )
}

function ResultSkeleton() {
  return (
    <div aria-label="Đang phân loại" className="flex flex-col gap-4">
      <Skeleton className="h-36 w-full" />
      <Skeleton className="h-72 w-full" />
      <Skeleton className="h-72 w-full" />
    </div>
  )
}

function EmptyResult() {
  return (
    <Card>
      <CardContent className="py-10 text-center text-base text-muted-foreground">
        Chưa có kết quả. Lấy một mẫu từ tập test (hoặc nhập tay) rồi bấm <strong>Phân loại</strong>.
      </CardContent>
    </Card>
  )
}

function PredictWorkspace({ meta }: { readonly meta: MetaResponse }) {
  const names = meta.features.map((feature) => feature.name)
  const session = usePredictSession(names)
  const { result } = session

  const trueClass =
    result?.origin.kind === 'sample' && !result.origin.edited ? result.origin.sample.trueClass : null

  return (
    <div className="grid h-full min-h-0 grid-cols-[minmax(0,47fr)_minmax(0,53fr)] gap-6">
      <div className="flex min-h-0 flex-col gap-4 overflow-y-auto pr-1 *:shrink-0">
        <SamplePicker onSample={session.loadSample} />
        <FlowForm
          features={meta.features}
          values={session.form.values}
          origin={session.form.origin}
          errors={session.fieldErrors}
          submitting={session.isPending}
          onChange={session.edit}
          onSubmit={session.submit}
          onClear={session.clear}
        />
      </div>
      <div className="flex min-h-0 flex-col gap-4 overflow-y-auto pr-1 *:shrink-0">
        <p role="status" className="sr-only">
          {result ? `Đã phân loại: ${result.response.predicted.class_name}` : ''}
        </p>
        {session.requestError !== null && <ErrorAlert error={session.requestError} onRetry={session.retry} />}
        {result === null && session.isPending && <ResultSkeleton />}
        {result === null && !session.isPending && <EmptyResult />}
        {result !== null && (
          <>
            <ResultHeader
              response={result.response}
              verdict={<OriginVerdict response={result.response} origin={result.origin} />}
            />
            <ProbabilityChart
              probabilities={result.response.probabilities}
              predictedName={result.response.predicted.class_name}
            />
            <TransformsPanel transforms={result.response.transforms} />
            {result.response.explanation && (
              <ShapWaterfall
                explanation={result.response.explanation}
                totalFeatures={Object.keys(result.response.processed_features).length}
                probabilities={result.response.probabilities}
                trueClass={trueClass}
                pending={session.isPending}
                onSelectClass={session.explainClass}
              />
            )}
          </>
        )}
      </div>
    </div>
  )
}

export function PredictPage() {
  const { data: meta, error, isPending, refetch } = useMeta()

  if (isPending) return <FormSkeleton />
  if (error) return <ErrorAlert error={error} onRetry={() => void refetch()} />
  return <PredictWorkspace meta={meta} />
}
