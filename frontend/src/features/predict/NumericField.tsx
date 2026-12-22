import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'
import { FieldShell } from './FieldShell'
import { errorId, noteId, warningId } from './fieldIds'
import { formatNumber } from './format'
import { rangeWarning } from './formState'
import type { FeatureInfo } from './types'

interface NumericFieldProps {
  readonly info: FeatureInfo
  readonly value: string
  readonly error?: string
  readonly note?: string
  readonly onChange: (value: string) => void
}

export function NumericField({ info, value, error, note, onChange }: NumericFieldProps) {
  const id = `field-${info.name}`
  const outside = note ? null : rangeWarning(value, info.range)
  const warning = outside
    ? `Ngoài khoảng p1–p99 của train (${formatNumber(outside.p1)} – ${formatNumber(outside.p99)}); vẫn gửi được.`
    : undefined
  const hintId = warning ? warningId(id) : note ? noteId(id) : undefined
  const describedBy = error ? errorId(id) : hintId

  return (
    <FieldShell id={id} name={info.name} description={info.description} error={error} warning={warning} note={note}>
      <Input
        id={id}
        type="text"
        inputMode="decimal"
        autoComplete="off"
        value={value}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        data-warning={warning ? 'true' : undefined}
        placeholder={info.range ? `p50 = ${formatNumber(info.range.p50)}` : undefined}
        onChange={(event) => onChange(event.target.value)}
        className={cn(
          'h-8 text-base tabular-nums md:text-base',
          warning && 'border-warning-border ring-3 ring-warning-border/30 focus-visible:border-warning-border',
        )}
      />
    </FieldShell>
  )
}
