import { Info } from 'lucide-react'
import type { ReactNode } from 'react'
import { Label } from '@/components/ui/label'
import { errorId, noteId, warningId } from './fieldIds'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'

interface FieldShellProps {
  readonly id: string
  readonly name: string
  readonly description: string
  readonly error?: string
  readonly warning?: string
  /** Thông tin trung tính, ví dụ giá trị sẽ được sửa ra sao. */
  readonly note?: string
  readonly children: ReactNode
}

/** Một dòng của form: tên + tooltip bên trái, ô nhập bên phải, lỗi/cảnh báo/ghi chú ngay dưới. Độ rộng cột do nhóm đặt. */
export function FieldShell({ id, name, description, error, warning, note, children }: FieldShellProps) {
  return (
    <div className="grid grid-cols-(--field-columns) items-center gap-x-2 gap-y-1 py-1">
      <div className="flex min-w-0 items-center gap-1.5">
        <Label id={`${id}-label`} htmlFor={id} className="min-w-0 font-mono text-[13px] whitespace-nowrap">
          {name}
        </Label>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              aria-label={`Mô tả ${name}`}
              className="shrink-0 rounded-full text-muted-foreground hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
            >
              <Info className="size-3.5" />
            </button>
          </TooltipTrigger>
          <TooltipContent side="top">{description}</TooltipContent>
        </Tooltip>
      </div>
      {children}
      {error && (
        <p id={errorId(id)} role="alert" className="col-span-2 text-sm font-medium text-danger">
          {error}
        </p>
      )}
      {!error && warning && (
        <p id={warningId(id)} className="col-span-2 text-sm text-warning">
          {warning}
        </p>
      )}
      {!error && !warning && note && (
        <p id={noteId(id)} className="col-span-2 text-sm text-muted-foreground">
          {note}
        </p>
      )}
    </div>
  )
}
