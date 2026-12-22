import { useEffect, useState } from 'react'
import { openEventStream } from '@/lib/api'
import { createFlowStore, EMPTY_LIVE_DATA } from './liveData'
import type { FlowEvent, StreamMode } from './types'

/** Gom sự kiện rồi mới cập nhật giao diện (docs/06 mục 5). */
export const FLUSH_MS = 250
/**
 * Không có luồng nào trong chừng này thì mở kết nối mới (chậm nhất cũng 1 luồng/giây). Cần vì backend tắt giữa chừng
 * thì proxy vẫn giữ kết nối mở, `EventSource` không báo gì.
 */
export const STALL_MS = 5000

export type StreamStatus = 'idle' | 'connecting' | 'live' | 'reconnecting' | 'paused' | 'error'

type Connection = Extract<StreamStatus, 'connecting' | 'live' | 'reconnecting'>

interface Settings {
  readonly mode: StreamMode
  readonly rate: number
  /** Chuỗi chữ số; rỗng = mỗi lần phát một chuỗi ngẫu nhiên. */
  readonly seed: string
}

interface Listener {
  readonly onFlows: (flows: readonly FlowEvent[]) => void
  readonly onConnection: (connection: Connection) => void
  readonly onFail: () => void
  readonly onStall: () => void
}

/** `received`: số luồng đã đếm, để kết nối mới nối tiếp chuỗi của `seed` thay vì phát lại từ đầu. */
function streamPath({ mode, rate, seed }: Settings, received: number): string {
  const query = new URLSearchParams({ mode, rate: String(rate) })
  if (seed) query.set('seed', seed)
  if (seed && received > 0) query.set('skip', String(received))
  return `/api/stream?${query}`
}

/** Mở `/api/stream`; trả hàm đóng kết nối (bỏ luôn các sự kiện chưa kịp hiện). */
function connect(settings: Settings, received: number, listener: Listener): () => void {
  let pending: FlowEvent[] = []
  let lastSeen = Date.now()
  const source = openEventStream(streamPath(settings, received))
  source.onopen = () => listener.onConnection('live')
  source.addEventListener('flow', (event) => {
    lastSeen = Date.now()
    pending.push(JSON.parse((event as MessageEvent<string>).data) as FlowEvent)
  })
  // CONNECTING: trình duyệt tự nối lại. CLOSED (vd backend tắt, proxy trả 502): bỏ hẳn.
  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED) return listener.onFail()
    // Trình duyệt tự nối lại bằng URL cũ, tức phát lại đoạn đã đếm: đóng, để `onStall` mở kết nối mới.
    if (settings.seed) source.close()
    listener.onConnection('reconnecting')
  }
  const timer = setInterval(() => {
    if (pending.length > 0) {
      listener.onFlows(pending)
      pending = []
    }
    if (Date.now() - lastSeen >= STALL_MS) listener.onStall()
  }, FLUSH_MS)

  return () => {
    clearInterval(timer)
    source.close()
  }
}

/** Trạng thái trang Giám sát: một `EventSource` khi đang phát, đóng khi tạm dừng hoặc rời trang. */
export function useFlowStream() {
  const [store] = useState(createFlowStore)
  const [data, setData] = useState(EMPTY_LIVE_DATA)
  const [settings, setSettings] = useState<Settings>({ mode: 'balanced', rate: 5, seed: '' })
  const [running, setRunning] = useState(false)
  const [failed, setFailed] = useState(false)
  const [connection, setConnection] = useState<Connection>('connecting')
  const [attempt, setAttempt] = useState(0) // tăng để thay một kết nối đã im lặng

  useEffect(() => {
    if (!running) return
    return connect(settings, store.total(), {
      onFlows: (flows) => setData(store.add(flows)),
      onConnection: setConnection,
      onFail: () => {
        setRunning(false)
        setFailed(true)
      },
      onStall: () => {
        setConnection('reconnecting')
        setAttempt((n) => n + 1)
      },
    })
  }, [running, settings, attempt, store])

  const stopped: StreamStatus = failed ? 'error' : data.totals.total > 0 ? 'paused' : 'idle'

  return {
    data,
    ...settings,
    running,
    status: running ? connection : stopped,
    start() {
      setConnection('connecting')
      setFailed(false)
      setRunning(true)
    },
    pause() {
      setRunning(false)
    },
    reset() {
      setRunning(false)
      setFailed(false)
      setData(store.clear())
    },
    setRate(rate: number) {
      setConnection('connecting')
      setSettings((current) => ({ ...current, rate }))
    },
    /** Hai chế độ lấy mẫu khác phân bố nên số đếm không cộng dồn được: xóa và đếm lại. */
    setMode(mode: StreamMode) {
      setConnection('connecting')
      setSettings((current) => ({ ...current, mode }))
      setData(store.clear())
    },
    /** Seed khác là chuỗi luồng khác: đếm lại từ 0. */
    setSeed(seed: string) {
      if (seed === settings.seed) return
      setSettings((current) => ({ ...current, seed }))
      setData(store.clear())
    },
  }
}

export type FlowStream = ReturnType<typeof useFlowStream>
