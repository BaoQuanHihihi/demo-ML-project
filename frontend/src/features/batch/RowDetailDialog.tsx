import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { formatNumber } from '@/features/predict/format'
import { RowDetail } from './RowDetail'
import type { BatchRow } from './types'

interface RowDetailDialogProps {
  readonly row: BatchRow | null
  readonly onClose: () => void
}

export function RowDetailDialog({ row, onClose }: RowDetailDialogProps) {
  return (
    <Dialog open={row !== null} onOpenChange={(open) => !open && onClose()}>
      {row && (
        <DialogContent className="max-h-[90vh] grid-cols-[minmax(0,1fr)] overflow-y-auto sm:max-w-3xl">
          <DialogHeader>
            <DialogTitle className="text-lg">Chi tiết dòng {formatNumber(row.row + 1)}</DialogTitle>
            <DialogDescription>Phân loại lại đúng 33 giá trị gốc của dòng này trong file.</DialogDescription>
          </DialogHeader>
          <RowDetail key={row.row} row={row} />
        </DialogContent>
      )}
    </Dialog>
  )
}
