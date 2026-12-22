import { FileSpreadsheet, Upload } from 'lucide-react'
import { useId, useRef, useState, type DragEvent } from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'

interface FileDropProps {
  readonly file: File | null
  readonly disabled: boolean
  readonly onFileChange: (file: File | null) => void
}

/** Chọn / kéo-thả một file CSV; chọn xong là chạy phân loại ngay. */
export function FileDrop({ file, disabled, onFileChange }: FileDropProps) {
  const inputId = useId()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault()
    setDragging(false)
    if (disabled) return
    onFileChange(event.dataTransfer.files.item(0))
  }

  return (
    <Card>
      <CardContent>
        <label
          htmlFor={inputId}
          onDragOver={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          className={cn(
            'flex cursor-pointer flex-col items-center gap-2 rounded-lg border-2 border-dashed p-8 text-center text-base',
            'focus-within:ring-3 focus-within:ring-ring/50',
            dragging ? 'border-primary bg-muted' : 'border-border',
          )}
        >
          {file ? <FileSpreadsheet aria-hidden className="size-8" /> : <Upload aria-hidden className="size-8" />}
          <span className="font-medium">{file ? file.name : 'Kéo-thả file CSV vào đây hoặc bấm để chọn'}</span>
          <span className="text-sm text-muted-foreground">
            CSV NetFlow gốc, cần đủ 33 cột đặc trưng; có thể kèm cột <code>Attack</code> làm nhãn thật.
          </span>
          <input
            ref={inputRef}
            id={inputId}
            type="file"
            accept=".csv,text/csv"
            className="sr-only"
            disabled={disabled}
            onChange={(event) => {
              onFileChange(event.target.files?.item(0) ?? null)
              event.target.value = '' // cho phép chọn lại đúng file đó lần sau
            }}
          />
        </label>
      </CardContent>
    </Card>
  )
}
