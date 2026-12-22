export interface RingBuffer<T> {
  readonly size: number
  push(item: T): void
  /** Bản sao, cũ nhất trước. */
  toArray(): T[]
  clear(): void
}

/**
 * Bộ đệm vòng sức chứa cố định: đầy thì ghi đè mục cũ nhất.
 * Cố ý ghi đè tại chỗ (ngoại lệ của quy tắc bất biến) để bộ nhớ không đổi khi luồng chạy lâu;
 * mảng bên trong không lộ ra ngoài.
 */
export function createRingBuffer<T>(capacity: number): RingBuffer<T> {
  if (!Number.isInteger(capacity) || capacity < 1) {
    throw new RangeError(`Sức chứa phải là số nguyên ≥ 1, nhận ${capacity}`)
  }
  let slots = new Array<T>(capacity)
  let next = 0
  let size = 0
  return {
    get size() {
      return size
    },
    push(item) {
      slots[next] = item
      next = (next + 1) % capacity
      size = Math.min(size + 1, capacity)
    },
    toArray() {
      if (size < capacity) return slots.slice(0, size)
      return [...slots.slice(next), ...slots.slice(0, next)]
    },
    clear() {
      slots = new Array<T>(capacity)
      next = 0
      size = 0
    },
  }
}
