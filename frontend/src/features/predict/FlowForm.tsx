import type { CSSProperties, ReactNode } from 'react'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardTitle } from '@/components/ui/card'
import { TooltipProvider } from '@/components/ui/tooltip'
import { CodeField } from './CodeField'
import { NumericField } from './NumericField'
import { repairNote } from './repairNote'
import type { FormOrigin, FormValues, MetaResponse } from './types'

/** Quá số này thì tóm tắt chỉ nêu vài tên đầu, để thông báo không chiếm hết form. */
const MAX_NAMED_ERRORS = 3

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
  const size = 'h-6 px-2 text-[13px]'
  if (origin.kind === 'manual') return <Badge variant="outline" className={size}>Nhập tay</Badge>
  if (origin.edited) {
    return <Badge variant="secondary" className={size}>Đã chỉnh sửa — không còn nhãn thật</Badge>
  }
  return <Badge variant="outline" className={size}>Mẫu test #{origin.sample.rowId}</Badge>
}

function ErrorSummary({ names }: { readonly names: readonly string[] }) {
  const hidden = names.length - MAX_NAMED_ERRORS
  const listed = names.slice(0, MAX_NAMED_ERRORS).join(', ')
  return (
    <Alert variant="destructive" className="rounded-none border-0 border-b px-4 text-danger">
      <AlertTitle className="text-base">Dữ liệu chưa hợp lệ</AlertTitle>
      <AlertDescription className="text-base text-danger!">
        {names.length} trường cần sửa: {listed}
        {hidden > 0 && ` và ${hidden} trường khác`}.
      </AlertDescription>
    </Alert>
  )
}

interface FieldGroupProps {
  readonly title: string
  /** Độ rộng cột tên và cột ô nhập, vừa tên dài nhất của nhóm. */
  readonly columns: string
  readonly children: ReactNode
}

/** Nhóm trường dạng danh sách một cột; tên nhóm dính ở đầu khi cuộn. */
function FieldGroup({ title, columns, children }: FieldGroupProps) {
  return (
    <div role="group" aria-label={title} style={{ '--field-columns': columns } as CSSProperties}>
      <h3 className="sticky top-0 z-10 border-y bg-muted px-4 py-1.5 text-sm font-semibold text-muted-foreground">
        {title}
      </h3>
      <div className="px-4 py-1.5">{children}</div>
    </div>
  )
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
  const errorNames = Object.keys(errors)

  const fieldProps = (info: MetaResponse['features'][number]) => ({
    info,
    value: values[info.name] ?? '',
    error: errors[info.name],
    note: repairNote(info.name, values),
    onChange: (value: string) => onChange(info.name, value),
  })

  return (
    <TooltipProvider delayDuration={150}>
      <Card className="min-h-0 flex-1 gap-0 py-0">
        <form
          noValidate
          aria-label="Đặc trưng của luồng"
          className="flex min-h-0 flex-1 flex-col"
          onSubmit={(event) => {
            event.preventDefault()
            onSubmit()
          }}
        >
          <div className="flex items-center justify-between gap-2 border-b px-4 py-3">
            <CardTitle className="text-lg whitespace-nowrap">Đặc trưng của luồng</CardTitle>
            <OriginNote origin={origin} />
          </div>
          {errorNames.length > 0 && <ErrorSummary names={errorNames} />}
          <div className="min-h-0 flex-1 overflow-y-auto">
            <p className="px-4 py-2.5 text-sm text-muted-foreground">
              Dữ liệu NetFlow gốc (NF-ToN-IoT-v2): {features.length} trường như trong CSV gốc; hệ thống tự sửa lỗi nProbe
              trước khi đưa vào model.
            </p>
            <FieldGroup title={`Mã / cờ (${codes.length})`} columns="11.25rem minmax(0,1fr)">
              {codes.map((info) => (
                <CodeField key={info.name} {...fieldProps(info)} />
              ))}
            </FieldGroup>
            <FieldGroup title={`Số đo (${numerical.length})`} columns="14.5rem minmax(0,1fr)">
              {numerical.map((info) => (
                <NumericField key={info.name} {...fieldProps(info)} />
              ))}
            </FieldGroup>
          </div>
          <div className="flex gap-2 border-t px-4 py-3">
            <Button type="submit" size="lg" disabled={submitting} className="h-10 flex-1 text-base">
              {submitting ? 'Đang phân loại…' : 'Phân loại'}
            </Button>
            <Button type="button" size="lg" variant="outline" onClick={onClear} className="h-10 px-3.5 text-base">
              Xóa form
            </Button>
          </div>
        </form>
      </Card>
    </TooltipProvider>
  )
}
