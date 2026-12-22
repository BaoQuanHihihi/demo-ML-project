import { FileSpreadsheet, Upload } from 'lucide-react'
import { useId, useState, type DragEvent } from 'react'
import { cn } from '@/lib/utils'

interface FileDropProps {
  readonly file: File | null
  readonly disabled: boolean
  readonly onFileChange: (file: File | null) => void
}

function Requirement() {
  return (
    <span className="text-sm text-muted-foreground">
      CSV NetFlow gốc, cần đủ 33 cột đặc trưng; có thể kèm cột <code>Attack</code> làm nhãn thật.
    </span>
  )
}

/** Khi chưa có file: vùng thả lớn giữa trang. */
function EmptyPrompt() {
  return (
    <>
      <span aria-hidden className="grid size-16 place-items-center rounded-full bg-accent text-primary">
        <Upload className="size-8" />
      </span>
      <span className="text-2xl font-semibold tracking-tight">Kéo-thả file CSV vào đây hoặc bấm để chọn</span>
      <Requirement />
    </>
  )
}

/** Sau khi đã chọn: một hàng gọn, nhường chỗ cho kết quả. */
function ChosenFile({ name }: { readonly name: string }) {
  return (
    <>
      <FileSpreadsheet aria-hidden className="size-7 shrink-0 text-primary" />
      <span className="flex min-w-0 flex-col">
        <span className="truncate text-lg leading-snug font-semibold">{name}</span>
        <Requirement />
      </span>
      <span className="ml-auto shrink-0 text-base font-medium text-primary">Kéo-thả file CSV khác hoặc bấm để chọn</span>
    </>
  )
}

/** Chọn / kéo-thả một file CSV; chọn xong là chạy phân loại ngay. */
export function FileDrop({ file, disabled, onFileChange }: FileDropProps) {
  const inputId = useId()
  const [dragging, setDragging] = useState(false)

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault()
    setDragging(false)
    if (disabled) return
    onFileChange(event.dataTransfer.files.item(0))
  }

  return (
    <label
      htmlFor={inputId}
      onDragOver={(event) => {
        event.preventDefault()
        setDragging(true)
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={cn(
        'flex shrink-0 cursor-pointer rounded-xl border-2 border-dashed bg-card text-base transition-colors',
        'hover:border-primary focus-within:ring-3 focus-within:ring-ring/50',
        file ? 'items-center gap-3 px-4 py-3' : 'min-h-[22rem] flex-col items-center justify-center gap-3 p-8 text-center',
        dragging ? 'border-primary bg-accent' : 'border-input',
        disabled && 'cursor-progress opacity-70',
      )}
    >
      {file ? <ChosenFile name={file.name} /> : <EmptyPrompt />}
      <input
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
  )
}
