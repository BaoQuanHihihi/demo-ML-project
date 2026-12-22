import { useQuery } from '@tanstack/react-query'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { FlowDetail } from '@/features/predict/FlowDetail'
import { OriginVerdict } from '@/features/predict/ResultHeader'
import { fetchTestRow } from '@/features/predict/predictApi'
import type { LiveFlow } from './types'

/** Sự kiện chỉ có `row_id`: lấy 33 giá trị của dòng test rồi phân loại lại như F1. */
function AlertDetail({ rowId, trueClass }: { readonly rowId: number; readonly trueClass: LiveFlow['true_class'] }) {
  const sample = useQuery({
    queryKey: ['test-row', rowId],
    queryFn: ({ signal }) => fetchTestRow(rowId, signal),
    staleTime: Infinity,
    retry: false,
  })
  const flowCount = sample.data?.flow_count ?? 0
  return (
    <FlowDetail
      features={sample.data?.features as Readonly<Record<string, number>> | undefined}
      sourceError={sample.error}
      onRetrySource={() => void sample.refetch()}
      trueClass={trueClass}
      verdict={(response) => (
        <OriginVerdict
          response={response}
          origin={{ kind: 'sample', sample: { rowId, trueClass, flowCount }, edited: false }}
        />
      )}
    />
  )
}

interface AlertDialogProps {
  readonly alert: LiveFlow | null
  readonly onClose: () => void
}

export function AlertDialog({ alert, onClose }: AlertDialogProps) {
  return (
    <Dialog open={alert !== null} onOpenChange={(open) => !open && onClose()}>
      {alert && (
        <DialogContent className="max-h-[90vh] grid-cols-[minmax(0,1fr)] overflow-y-auto sm:max-w-3xl">
          <DialogHeader>
            <DialogTitle className="text-lg">Chi tiết cảnh báo</DialogTitle>
            <DialogDescription>Phân loại lại đúng 33 giá trị gốc của dòng test đã phát.</DialogDescription>
          </DialogHeader>
          <AlertDetail key={alert.id} rowId={alert.row_id} trueClass={alert.true_class} />
        </DialogContent>
      )}
    </Dialog>
  )
}
