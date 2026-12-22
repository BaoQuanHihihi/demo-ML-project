import { ErrorAlert } from '@/components/ErrorAlert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { CompareTable } from '@/features/report/CompareTable'
import { ConfusionMatrix } from '@/features/report/ConfusionMatrix'
import { KCurve } from '@/features/report/KCurve'
import { MetricCards } from '@/features/report/MetricCards'
import { PerClassTable } from '@/features/report/PerClassTable'
import { SeedTable } from '@/features/report/SeedTable'
import { ShapGlobal } from '@/features/report/ShapGlobal'
import { formatNumber } from '@/features/predict/format'
import { useReport } from '@/features/report/reportApi'
import type { ReportResponse } from '@/features/report/types'

function ReportSkeleton() {
  return (
    <div aria-label="Đang tải kết quả" className="flex flex-col gap-4">
      <Skeleton className="h-32 w-full" />
      <Skeleton className="h-64 w-full" />
      <Skeleton className="h-80 w-full" />
    </div>
  )
}

function ConfusionSection({ report }: { readonly report: ReportResponse }) {
  const { labels, counts } = report.confusion_matrix
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Confusion matrix của model đang chạy (tập test, seed {report.meta.deployed_seed})</CardTitle>
      </CardHeader>
      <CardContent>
        <ConfusionMatrix labels={labels} counts={counts} unit="dòng" />
      </CardContent>
    </Card>
  )
}

export function ReportPage() {
  const { data: report, error, isPending, refetch } = useReport()

  if (isPending) return <ReportSkeleton />
  if (error) return <ErrorAlert error={error} onRetry={() => void refetch()} />
  const { meta } = report
  const nUniqueRows = meta.n_train_rows + meta.n_val_rows + meta.n_test_rows
  return (
    <div className="relative flex h-full min-h-0 flex-col gap-4 overflow-y-auto pr-1 *:shrink-0">
      <MetricCards report={report} />
      <CompareTable report={report} />
      <PerClassTable report={report} />
      <ConfusionSection report={report} />
      <SeedTable report={report} />
      <KCurve report={report} />
      <ShapGlobal report={report} />
      <p className="text-sm text-muted-foreground">
        Nguồn: ML-project-20261, <code>{meta.run}</code>. NF-ToN-IoT-v2 có {formatNumber(meta.n_csv_rows)} dòng, bỏ trùng còn{' '}
        {formatNumber(nUniqueRows)} dòng, chia 60/20/20; tập test có {formatNumber(meta.n_test_rows)} dòng.
      </p>
    </div>
  )
}
