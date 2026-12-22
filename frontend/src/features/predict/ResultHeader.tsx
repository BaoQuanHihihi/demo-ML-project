import type { ReactNode } from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { ClassBadge } from '@/components/ClassBadge'
import { cn } from '@/lib/utils'
import { formatNumber, formatPercent } from './format'
import type { FormOrigin, PredictResponse } from './types'

interface OriginVerdictProps {
  readonly response: PredictResponse
  /** Nguồn của dữ liệu đã gửi đi (không phải của form hiện tại). */
  readonly origin: FormOrigin
}

interface ResultHeaderProps {
  readonly response: PredictResponse
  /** Dòng đối chiếu với nhãn thật, tùy nơi lấy luồng (form, mẫu test, dòng CSV). */
  readonly verdict: ReactNode
  /** Form đã đổi sau lần phân loại này: kết luận chuyển sang màu phụ. */
  readonly stale?: boolean
}

export function LabelMatch({ correct, trueClass }: { readonly correct: boolean; readonly trueClass: string }) {
  return (
    <span className={cn('text-lg font-semibold', correct ? 'text-success' : 'text-danger')}>
      {correct ? '✓ Đúng' : '✗ Sai'} <span className="text-base font-normal text-foreground">(nhãn thật: {trueClass})</span>
    </span>
  )
}

export function OriginVerdict({ response, origin }: OriginVerdictProps) {
  if (origin.kind === 'manual') {
    return <span className="text-muted-foreground">Nhập tay — không có nhãn thật để đối chiếu</span>
  }
  if (origin.edited) {
    return <span className="text-muted-foreground">Đã chỉnh sửa — không còn nhãn thật để đối chiếu</span>
  }
  const { trueClass, rowId, flowCount } = origin.sample
  const correct = trueClass === response.predicted.class_name
  return (
    <span className="flex flex-wrap items-baseline gap-x-3">
      <LabelMatch correct={correct} trueClass={trueClass} />
      <span className="text-muted-foreground">
        mẫu test #{rowId} · đại diện cho {formatNumber(flowCount)} luồng trong CSV gốc
      </span>
    </span>
  )
}

/** Điểm nhìn chính của kết quả: lớp dự đoán, độ tin cậy, đối chiếu nhãn thật. */
export function ResultHeader({ response, verdict, stale = false }: ResultHeaderProps) {
  const { predicted, is_attack: isAttack, warnings } = response
  return (
    <div className="flex flex-col gap-2 px-4 pt-3.5 pb-4">
      <div className="flex items-center justify-between gap-4 text-base text-muted-foreground">
        <span className="flex items-center gap-2.5">
          Lớp dự đoán
          <Badge
            variant={isAttack ? 'default' : 'secondary'}
            className={cn('h-6 px-2.5 text-sm font-semibold', isAttack && 'bg-danger text-card')}
          >
            {isAttack ? 'Tấn công' : 'Bình thường'}
          </Badge>
        </span>
        <span>Độ tin cậy</span>
      </div>
      <div className={cn('flex items-baseline justify-between gap-4', stale && 'text-muted-foreground')}>
        <h2 className="text-5xl leading-none font-bold tracking-tight">
          <ClassBadge name={predicted.class_name} className="gap-3 [&>span:first-child]:size-6" />
        </h2>
        <span className="text-4xl leading-none font-semibold tracking-tight tabular-nums">
          {formatPercent(predicted.probability)}
        </span>
      </div>
      <p className="mt-1 text-base">{verdict}</p>
      {warnings.length > 0 && (
        <Alert className="border-warning-border bg-warning-surface text-warning">
          <AlertDescription className="max-h-24 overflow-y-auto text-base text-warning">
            <ul className="list-inside list-disc">
              {warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}
    </div>
  )
}
