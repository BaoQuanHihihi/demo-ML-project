const INTEGER_FORMAT = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 })
const DECIMAL_FORMAT = new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 })

const MINUS = '\u2212'
const TINY_PROBABILITY = 0.0005

export function formatNumber(value: number): string {
  return Number.isInteger(value) ? INTEGER_FORMAT.format(value) : DECIMAL_FORMAT.format(value)
}

/** Xác suất 0..1 → "99.8%"; rất nhỏ → "<0.1%" để không hiện "0.0%" gây hiểu nhầm là bằng 0. */
export function formatPercent(probability: number): string {
  if (probability > 0 && probability < TINY_PROBABILITY) return '<0.1%'
  return `${(probability * 100).toFixed(1)}%`
}

/** Số có dấu rõ ràng (+2.10 / −0.35) — dấu không chỉ dựa vào màu. */
export function formatSigned(value: number, digits = 2): string {
  const text = Math.abs(value).toFixed(digits)
  if (Number(text) === 0) return text
  return `${value < 0 ? MINUS : '+'}${text}`
}

/** Giá trị dạng mã kèm nhãn: `6 · TCP`, `22 · SYN|RST|ACK`; không có nhãn (nDPI `7.178`) thì chỉ hiện số. */
export function codeText(value: number, label: string | null): string {
  return label ? `${value} · ${label}` : String(value)
}
