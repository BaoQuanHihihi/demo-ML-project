import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { ConfusionMatrix } from '@/features/report/ConfusionMatrix'
import { BatchMetricCards } from './BatchMetricCards'
import { BatchSummary } from './BatchSummary'
import { ClassDistribution } from './ClassDistribution'
import { ResultsTable } from './ResultsTable'
import type { BatchResponse } from './types'

/** Toàn bộ khu kết quả của một lần chạy (tóm tắt, chỉ số nếu có nhãn, phân bố, confusion matrix, bảng). */
export function BatchResults({ result, fileName }: { readonly result: BatchResponse; readonly fileName: string }) {
  const { metrics } = result
  return (
    <>
      <BatchSummary result={result} />
      {metrics && <BatchMetricCards metrics={metrics} />}
      <ClassDistribution distribution={result.class_distribution} />
      {metrics && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Confusion matrix (đếm dòng)</CardTitle>
          </CardHeader>
          <CardContent>
            <ConfusionMatrix labels={metrics.confusion_matrix.labels} counts={metrics.confusion_matrix.counts} unit="dòng" />
          </CardContent>
        </Card>
      )}
      <ResultsTable rows={result.rows} hasLabels={metrics !== null} fileName={fileName} />
    </>
  )
}
