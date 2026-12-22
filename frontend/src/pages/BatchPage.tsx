import { useState } from 'react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { Skeleton } from '@/components/ui/skeleton'
import { BatchResults } from '@/features/batch/BatchResults'
import { FileDrop } from '@/features/batch/FileDrop'
import { describeDetails, missingColumns } from '@/features/batch/errorDetails'
import { useBatchRun } from '@/features/batch/batchApi'
import { ApiError } from '@/lib/api'

function BatchSkeleton() {
  return (
    <div role="status" aria-label="Đang phân loại" className="flex flex-col gap-4">
      <Skeleton className="h-40 w-full" />
      <Skeleton className="h-32 w-full" />
      <Skeleton className="h-72 w-full" />
    </div>
  )
}

/** Thiếu cột: tên cột chỉ hiện một lần, dạng danh sách, nên câu mô tả chỉ nêu số lượng. */
function BatchError({ error, onRetry }: { readonly error: unknown; readonly onRetry: () => void }) {
  const details = error instanceof ApiError ? error.details : null
  const missing = missingColumns(details)
  const lines = describeDetails(details, { skipMissingColumns: true })
  const description =
    missing.length > 0 ? `File thiếu ${missing.length} cột bắt buộc, chưa phân loại dòng nào.` : undefined
  return (
    <ErrorAlert error={error} onRetry={onRetry} description={description}>
      {missing.length > 0 && (
        <ul aria-label="Cột bị thiếu" className="mt-2 flex flex-wrap gap-2">
          {missing.map((name) => (
            <li key={name} className="rounded-md border bg-muted px-2 py-0.5 font-mono text-sm text-foreground">
              {name}
            </li>
          ))}
        </ul>
      )}
      {lines.length > 0 && (
        <ul aria-label="Chi tiết lỗi" className="mt-2 list-disc pl-6">
          {lines.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
    </ErrorAlert>
  )
}

export function BatchPage() {
  const [file, setFile] = useState<File | null>(null)
  const [runId, setRunId] = useState(0)
  const run = useBatchRun()

  function start(chosen: File) {
    setFile(chosen)
    setRunId((id) => id + 1) // làm mới trạng thái bảng (trang, bộ lọc) của lần chạy trước
    run.mutate(chosen)
  }

  return (
    <div className="flex flex-col gap-4">
      <FileDrop file={file} disabled={run.isPending} onFileChange={(chosen) => chosen && start(chosen)} />
      {run.isPending && <BatchSkeleton />}
      {run.isError && <BatchError error={run.error} onRetry={() => file && start(file)} />}
      {run.isSuccess && <BatchResults key={runId} result={run.data} fileName={file?.name ?? 'batch.csv'} />}
    </div>
  )
}
