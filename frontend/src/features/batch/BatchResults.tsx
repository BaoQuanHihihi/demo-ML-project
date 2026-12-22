import { SectionCard } from '@/components/SectionCard'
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
        <SectionCard title="Confusion matrix (đếm dòng)">
          <ConfusionMatrix labels={metrics.confusion_matrix.labels} counts={metrics.confusion_matrix.counts} unit="dòng" />
        </SectionCard>
      )}
      <ResultsTable rows={result.rows} hasLabels={metrics !== null} fileName={fileName} />
    </>
  )
}
