import { History } from 'lucide-react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { EmptyResult } from './EmptyResult'
import { ProbabilityChart } from './ProbabilityChart'
import { OriginVerdict, ResultHeader } from './ResultHeader'
import { ShapWaterfall } from './ShapWaterfall'
import { staleNotice } from './staleNotice'
import { TransformsPanel } from './TransformsPanel'
import type { PredictResult, PredictSession } from './usePredictSession'

function ResultSkeleton() {
  return (
    <div aria-label="Đang phân loại" className="flex flex-col gap-6 p-4">
      <Skeleton className="h-28 w-full" />
      <Skeleton className="h-64 w-full" />
      <Skeleton className="h-28 w-full" />
    </div>
  )
}

function StaleNotice({ text }: { readonly text: string }) {
  return (
    <p className="flex items-start gap-2 border-b border-warning-border bg-warning-surface px-4 py-2.5 text-base text-warning">
      <History aria-hidden className="mt-1 size-4 shrink-0" />
      <span>
        <span className="block font-semibold">{text}</span>
        Bấm Phân loại để cập nhật.
      </span>
    </p>
  )
}

interface ResultViewProps {
  readonly result: PredictResult
  readonly session: PredictSession
}

/** Kết luận đứng yên phía trên; xác suất, sửa lỗi nProbe và SHAP cuộn bên dưới. */
function ResultView({ result, session }: ResultViewProps) {
  const { response, origin } = result
  const trueClass = origin.kind === 'sample' && !origin.edited ? origin.sample.trueClass : null
  const stale = staleNotice(result, session.form)

  return (
    <>
      {stale !== null && <StaleNotice text={stale} />}
      <ResultHeader
        response={response}
        verdict={<OriginVerdict response={response} origin={origin} />}
        stale={stale !== null}
      />
      <div className="min-h-0 flex-1 divide-y overflow-y-auto border-t">
        <ProbabilityChart
          probabilities={response.probabilities}
          predictedName={response.predicted.class_name}
        />
        <TransformsPanel transforms={response.transforms} />
        {response.explanation && (
          <ShapWaterfall
            explanation={response.explanation}
            totalFeatures={Object.keys(response.processed_features).length}
            probabilities={response.probabilities}
            trueClass={trueClass}
            pending={session.isPending}
            onSelectClass={session.explainClass}
          />
        )}
      </div>
    </>
  )
}

export function ResultPanel({ session }: { readonly session: PredictSession }) {
  const { result, isPending, requestError } = session
  const hasInput = Object.values(session.form.values).some((value) => value.trim() !== '')

  return (
    <div className="flex min-h-0 flex-col gap-4">
      <p role="status" className="sr-only">
        {result ? `Đã phân loại: ${result.response.predicted.class_name}` : ''}
      </p>
      {requestError !== null && <ErrorAlert error={requestError} onRetry={session.retry} />}
      <Card className="min-h-0 flex-1 gap-0 py-0">
        {result !== null && <ResultView result={result} session={session} />}
        {result === null && (isPending ? <ResultSkeleton /> : <EmptyResult hasInput={hasInput} />)}
      </Card>
    </div>
  )
}
