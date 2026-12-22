import { ErrorAlert } from '@/components/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import { FlowForm } from '@/features/predict/FlowForm'
import { useMeta } from '@/features/predict/predictApi'
import { ResultPanel } from '@/features/predict/ResultPanel'
import { SamplePicker } from '@/features/predict/SamplePicker'
import type { MetaResponse } from '@/features/predict/types'
import { usePredictSession } from '@/features/predict/usePredictSession'

/** Hai cột cao vừa màn hình; mỗi thẻ tự cuộn bên trong nên viền không bị cắt. */
const LAYOUT =
  'grid h-full min-h-[31rem] grid-cols-[minmax(0,47fr)_minmax(0,53fr)] grid-rows-[minmax(0,1fr)] gap-4'

function FormSkeleton() {
  return (
    <div aria-label="Đang tải biểu mẫu" className={LAYOUT}>
      <div className="flex min-h-0 flex-col gap-4">
        <Skeleton className="h-36 w-full" />
        <Skeleton className="w-full flex-1" />
      </div>
      <Skeleton className="h-full w-full" />
    </div>
  )
}

function PredictWorkspace({ meta }: { readonly meta: MetaResponse }) {
  const names = meta.features.map((feature) => feature.name)
  const session = usePredictSession(names)

  return (
    <div className={LAYOUT}>
      <div className="flex min-h-0 flex-col gap-4">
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
      <ResultPanel session={session} />
    </div>
  )
}

export function PredictPage() {
  const { data: meta, error, isPending, refetch } = useMeta()

  if (isPending) return <FormSkeleton />
  if (error) return <ErrorAlert error={error} onRetry={() => void refetch()} />
  return <PredictWorkspace meta={meta} />
}
