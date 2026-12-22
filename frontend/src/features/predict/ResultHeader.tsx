import type { ReactNode } from 'react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent } from '@/components/ui/card'
import { ClassBadge } from '@/components/ClassBadge'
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
}

export function LabelMatch({ correct, trueClass }: { readonly correct: boolean; readonly trueClass: string }) {
  return (
    <span className={correct ? 'font-semibold text-green-700' : 'font-semibold text-red-700'}>
      {correct ? '✓ Đúng' : '✗ Sai'} <span className="font-normal text-foreground">(nhãn thật: {trueClass})</span>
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
    <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <LabelMatch correct={correct} trueClass={trueClass} />
      <span className="text-muted-foreground">
        mẫu test #{rowId} · đại diện cho {formatNumber(flowCount)} luồng trong CSV gốc
      </span>
    </span>
  )
}

export function ResultHeader({ response, verdict }: ResultHeaderProps) {
  const { predicted, is_attack: isAttack, warnings } = response
  return (
    <Card>
      <CardContent className="flex flex-col gap-2">
        <div className="flex items-start justify-between gap-4">
          <div className="flex flex-col">
            <span className="text-sm text-muted-foreground">Lớp dự đoán</span>
            <h2 className="text-4xl font-bold">
              <ClassBadge name={predicted.class_name} className="gap-3 [&>span:first-child]:size-5" />
            </h2>
          </div>
          <div className="flex flex-col items-end">
            <span className="text-4xl font-bold tabular-nums">{formatPercent(predicted.probability)}</span>
            <span className="text-sm text-muted-foreground">độ tin cậy</span>
            <Badge variant={isAttack ? 'destructive' : 'secondary'} className="mt-1 h-6 px-3 text-sm">
              {isAttack ? 'Tấn công' : 'Bình thường'}
            </Badge>
          </div>
        </div>
        <p className="text-base">{verdict}</p>
        {warnings.length > 0 && (
          <Alert className="border-amber-500 text-amber-900">
            <AlertDescription className="text-sm text-amber-900">
              <ul className="list-inside list-disc">
                {warnings.map((warning) => (
                  <li key={warning}>{warning}</li>
                ))}
              </ul>
            </AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  )
}
