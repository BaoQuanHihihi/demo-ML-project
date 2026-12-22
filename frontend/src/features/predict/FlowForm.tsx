import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { TooltipProvider } from '@/components/ui/tooltip'
import { CodeField } from './CodeField'
import { NumericField } from './NumericField'
import { repairNote } from './repairNote'
import type { FormOrigin, FormValues, MetaResponse } from './types'

interface FlowFormProps {
  readonly features: MetaResponse['features']
  readonly values: FormValues
  readonly origin: FormOrigin
  readonly errors: Readonly<Record<string, string>>
  readonly submitting: boolean
  readonly onChange: (name: string, value: string) => void
  readonly onSubmit: () => void
  readonly onClear: () => void
}

function OriginNote({ origin }: { readonly origin: FormOrigin }) {
  if (origin.kind === 'manual') return <Badge variant="outline">Nhập tay</Badge>
  if (origin.edited) {
    return <Badge variant="secondary">Đã chỉnh sửa — không còn nhãn thật</Badge>
  }
  return <Badge variant="outline">Mẫu test #{origin.sample.rowId}</Badge>
}

export function FlowForm({
  features,
  values,
  origin,
  errors,
  submitting,
  onChange,
  onSubmit,
  onClear,
}: FlowFormProps) {
  const codes = features.filter((feature) => feature.kind === 'code')
  const numerical = features.filter((feature) => feature.kind === 'numerical')
  const errorCount = Object.keys(errors).length

  return (
    <TooltipProvider delayDuration={150}>
      <Card className="overflow-visible">
        <CardHeader className="gap-1">
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg">Đặc trưng của luồng</CardTitle>
            <OriginNote origin={origin} />
          </div>
          <CardDescription className="text-sm">
            Dữ liệu NetFlow gốc (NF-ToN-IoT-v2): {features.length} trường như trong CSV gốc; hệ thống tự sửa lỗi nProbe
            trước khi đưa vào model.
          </CardDescription>
        </CardHeader>
        <CardContent className="px-3">
          <form
            noValidate
            aria-label="Đặc trưng của luồng"
            className="flex flex-col gap-4"
            onSubmit={(event) => {
              event.preventDefault()
              onSubmit()
            }}
          >
            {errorCount > 0 && (
              <Alert variant="destructive">
                <AlertTitle className="text-base">Dữ liệu chưa hợp lệ</AlertTitle>
                <AlertDescription className="text-base">
                  {errorCount} trường cần sửa: {Object.keys(errors).join(', ')}.
                </AlertDescription>
              </Alert>
            )}
            <fieldset className="flex flex-col gap-3">
              <legend className="mb-2 text-sm font-semibold text-muted-foreground">
                Mã / cờ ({codes.length})
              </legend>
              <div className="grid grid-cols-2 gap-x-3 gap-y-3">
                {codes.map((info) => (
                  <CodeField
                    key={info.name}
                    info={info}
                    value={values[info.name] ?? ''}
                    error={errors[info.name]}
                    note={repairNote(info.name, values)}
                    onChange={(value) => onChange(info.name, value)}
                  />
                ))}
              </div>
            </fieldset>
            <fieldset className="flex flex-col gap-3">
              <legend className="mb-2 text-sm font-semibold text-muted-foreground">Số đo ({numerical.length})</legend>
              <div className="grid grid-cols-2 gap-x-3 gap-y-3">
                {numerical.map((info) => (
                  <NumericField
                    key={info.name}
                    info={info}
                    value={values[info.name] ?? ''}
                    error={errors[info.name]}
                    note={repairNote(info.name, values)}
                    onChange={(value) => onChange(info.name, value)}
                  />
                ))}
              </div>
            </fieldset>
            <div className="sticky bottom-0 -mx-3 flex gap-2 border-t bg-card px-3 py-3">
              <Button type="submit" size="lg" disabled={submitting} className="flex-1 text-base">
                {submitting ? 'Đang phân loại…' : 'Phân loại'}
              </Button>
              <Button type="button" size="lg" variant="outline" onClick={onClear} className="text-base">
                Xóa form
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </TooltipProvider>
  )
}
