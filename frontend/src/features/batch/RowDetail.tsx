import { FlowDetail } from '@/features/predict/FlowDetail'
import { useMeta } from '@/features/predict/predictApi'
import { LabelMatch } from '@/features/predict/ResultHeader'
import type { BatchRow } from './types'

function Verdict({ row }: { readonly row: BatchRow }) {
  if (row.true_class === null) {
    return <span className="text-muted-foreground">File không có nhãn thật để đối chiếu</span>
  }
  return <LabelMatch correct={row.true_class === row.pred_class} trueClass={row.true_class} />
}

/** 33 giá trị của dòng được gắn tên theo thứ tự cột của `/api/meta`. */
export function RowDetail({ row }: { readonly row: BatchRow }) {
  const meta = useMeta()
  const features =
    meta.data && Object.fromEntries(meta.data.features.map((feature, i) => [feature.name, row.features[i]]))
  return (
    <FlowDetail
      features={features}
      sourceError={meta.error}
      onRetrySource={() => void meta.refetch()}
      trueClass={row.true_class}
      verdict={() => <Verdict row={row} />}
    />
  )
}
