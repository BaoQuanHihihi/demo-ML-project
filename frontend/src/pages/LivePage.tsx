import { useState } from 'react'
import { ErrorAlert } from '@/components/ErrorAlert'
import { AlertDialog } from '@/features/live/AlertDialog'
import { AlertList } from '@/features/live/AlertList'
import { ClassCounters } from '@/features/live/ClassCounters'
import { LiveControls } from '@/features/live/LiveControls'
import { LiveStats } from '@/features/live/LiveStats'
import { Timeline } from '@/features/live/Timeline'
import type { LiveFlow } from '@/features/live/types'
import { useFlowStream } from '@/features/live/useFlowStream'
import { ApiError } from '@/lib/api'

/** `EventSource` không cho biết mã lỗi: coi như mất kết nối; model chưa nạp đã có chỉ báo ở header. */
const STREAM_ERROR = new ApiError(0, 'NETWORK_ERROR', 'Không kết nối được backend (:8000)')

export function LivePage() {
  const stream = useFlowStream()
  const [selected, setSelected] = useState<LiveFlow | null>(null)
  const { totals, timeline, alerts } = stream.data

  return (
    <div className="flex h-full min-h-0 flex-col gap-3 overflow-y-auto pr-1 *:shrink-0">
      <LiveControls stream={stream} />
      {stream.status === 'error' && <ErrorAlert error={STREAM_ERROR} onRetry={stream.start} />}
      <LiveStats totals={totals} status={stream.status} rate={stream.rate} />
      <div className="grid grid-cols-[minmax(0,1fr)_28rem] gap-3">
        <Timeline columns={timeline} />
        <AlertList alerts={alerts} onSelect={setSelected} />
      </div>
      <ClassCounters byClass={totals.byClass} />
      <AlertDialog alert={selected} onClose={() => setSelected(null)} />
    </div>
  )
}
