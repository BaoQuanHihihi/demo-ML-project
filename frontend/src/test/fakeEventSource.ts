/** Thay `EventSource` (jsdom không có): test tự mở, phát sự kiện và gây lỗi. */
export class FakeEventSource {
  static readonly CONNECTING = 0
  static readonly OPEN = 1
  static readonly CLOSED = 2
  static instances: FakeEventSource[] = []

  readonly url: string
  readyState: number = FakeEventSource.CONNECTING
  onopen: (() => void) | null = null
  onerror: (() => void) | null = null
  private readonly listeners = new Map<string, (event: { data: string }) => void>()

  constructor(url: string) {
    this.url = url
    FakeEventSource.instances.push(this)
  }

  static get last(): FakeEventSource {
    const source = FakeEventSource.instances.at(-1)
    if (!source) throw new Error('Chưa mở EventSource nào')
    return source
  }

  addEventListener(type: string, listener: (event: { data: string }) => void) {
    this.listeners.set(type, listener)
  }

  close() {
    this.readyState = FakeEventSource.CLOSED
  }

  open() {
    this.readyState = FakeEventSource.OPEN
    this.onopen?.()
  }

  emit(type: string, data: unknown) {
    if (this.readyState === FakeEventSource.CLOSED) return
    this.listeners.get(type)?.({ data: JSON.stringify(data) })
  }

  /** `CONNECTING`: trình duyệt tự nối lại; `CLOSED`: bỏ hẳn (vd proxy trả 502). */
  fail(readyState: number) {
    this.readyState = readyState
    this.onerror?.()
  }
}
