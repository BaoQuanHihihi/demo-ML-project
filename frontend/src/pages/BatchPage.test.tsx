import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import type { BatchResponse, BatchRow } from '@/features/batch/types'
import { CLASS_NAMES } from '@/lib/classColors'
import { BatchPage } from './BatchPage'

function makeRow(n: number, pred: BatchRow['pred_class'], truth: BatchRow['true_class']): BatchRow {
  return { row: n, pred_class: pred, confidence: 0.99, true_class: truth, probabilities: [], features: [] }
}

function makeResponse(overrides: Partial<BatchResponse> = {}): BatchResponse {
  const rows = [
    ...Array.from({ length: 119 }, (_, i) => makeRow(i, 'DDoS', 'DDoS')),
    makeRow(119, 'Benign', 'DDoS'),
  ]
  return {
    n_rows: 122,
    n_valid: 120,
    n_rejected: 2,
    rejected: [
      { row: 4, reason: 'IN_BYTES không phải số' },
      { row: 9, reason: 'L7_PROTO phải ≤ 65535' },
    ],
    elapsed_ms: 412,
    class_distribution: { Benign: 1, DDoS: 119 },
    metrics: {
      has_labels: true,
      accuracy: 0.9917,
      macro_f1: 0.6543,
      per_class: [],
      confusion_matrix: {
        labels: [...CLASS_NAMES],
        counts: CLASS_NAMES.map((_, i) => CLASS_NAMES.map((__, j) => (i === 3 && j === 3 ? 119 : i === 3 && j === 0 ? 1 : 0))),
      },
    },
    rows,
    ...overrides,
  }
}

function renderPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <BatchPage />
    </QueryClientProvider>,
  )
}

/** jsdom FormData không đi qua fetch của Node/msw → chặn fetch trả JSON/lỗi mong muốn. */
function mockFetch(body: unknown, status = 200) {
  return vi
    .spyOn(globalThis, 'fetch')
    .mockResolvedValue(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }))
}

async function uploadCsv(name = 'flows.csv') {
  const file = new File(['L7_PROTO\n1\n'], name, { type: 'text/csv' })
  await userEvent.upload(screen.getByLabelText(/Kéo-thả file CSV/), file)
}

afterEach(() => vi.restoreAllMocks())

test('uploading a file runs the classification and shows summary, metrics, distribution and table', async () => {
  mockFetch(makeResponse())
  renderPage()

  await uploadCsv()

  const summary = await screen.findByText('Tóm tắt')
  expect(summary).toBeInTheDocument()
  expect(screen.getByText('412 ms')).toBeInTheDocument()
  expect(screen.getByText('Dòng 5: IN_BYTES không phải số')).toBeInTheDocument()
  expect(screen.getByText('Dòng 10: L7_PROTO phải ≤ 65535')).toBeInTheDocument()
  expect(screen.getByText('0.9917')).toBeInTheDocument()
  expect(screen.getByText('0.6543')).toBeInTheDocument()
  expect(screen.getByRole('table', { name: 'Confusion matrix (dòng)' })).toBeInTheDocument()
  expect(within(screen.getByRole('list', { name: 'Số dòng theo lớp dự đoán' })).getAllByRole('listitem')).toHaveLength(2)
  expect(screen.getByText('1–50 / 120 dòng')).toBeInTheDocument()
})

test('pagination moves 50 rows at a time and "chỉ dòng sai" keeps only misclassified rows', async () => {
  mockFetch(makeResponse())
  renderPage()
  await uploadCsv()
  await screen.findByText('1–50 / 120 dòng')

  await userEvent.click(screen.getByRole('button', { name: 'Trang sau' }))
  expect(screen.getByText('51–100 / 120 dòng')).toBeInTheDocument()

  await userEvent.click(screen.getByRole('checkbox', { name: 'Chỉ dòng sai' }))

  expect(screen.getByText('1–1 / 1 dòng')).toBeInTheDocument()
  const table = screen.getByRole('table', { name: 'Kết quả từng dòng' })
  expect(within(table).getByText('120')).toBeInTheDocument() // dòng 119 (0-based) hiển thị là #120
  expect(within(table).getByText('Sai')).toBeInTheDocument()
})

test('file without labels hides metrics, the confusion matrix and the wrong-only filter', async () => {
  const unlabeled = makeResponse({
    metrics: null,
    n_rejected: 0,
    rejected: [],
    rows: [makeRow(0, 'XSS', null)],
    class_distribution: { XSS: 1 },
  })
  mockFetch(unlabeled)
  renderPage()

  await uploadCsv()

  await screen.findByText('Tóm tắt')
  expect(screen.queryByText('Accuracy')).not.toBeInTheDocument()
  expect(screen.queryByRole('table', { name: /Confusion matrix/ })).not.toBeInTheDocument()
  expect(screen.queryByRole('checkbox', { name: 'Chỉ dòng sai' })).not.toBeInTheDocument()
})

test('labelled file shows exactly two metric cards: Accuracy and per-flow Macro-F1', async () => {
  mockFetch(makeResponse())
  renderPage()

  await uploadCsv()

  const cards = await screen.findByRole('region', { name: 'Chỉ số của lô' })
  expect(within(cards).getByText('Accuracy')).toBeInTheDocument()
  expect(within(cards).getByText('Macro-F1 theo luồng')).toBeInTheDocument()
  expect(within(cards).getByText('0.9917')).toBeInTheDocument()
  expect(within(cards).getByText('0.6543')).toBeInTheDocument()
  expect(screen.queryByText(/Pattern/)).not.toBeInTheDocument()
  expect(screen.queryByText(/Traffic/)).not.toBeInTheDocument()
  expect(screen.queryByText('Định dạng nhận diện')).not.toBeInTheDocument()
})

test('describes the input as raw NetFlow CSV with 33 required columns and no format picker', () => {
  renderPage()

  expect(screen.getByText(/CSV NetFlow gốc, cần đủ 33 cột đặc trưng/)).toBeInTheDocument()
  expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
  expect(screen.queryByText(/processed/i)).not.toBeInTheDocument()
})

test('chosen file is uploaded as multipart and classified without any extra button', async () => {
  const fetchSpy = mockFetch(makeResponse())
  renderPage()
  expect(screen.queryByRole('button', { name: 'Phân loại' })).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /file mẫu/ })).not.toBeInTheDocument()

  await uploadCsv()

  await screen.findByText('Tóm tắt')
  expect(screen.getByText('flows.csv')).toBeInTheDocument()
  const [path, init] = fetchSpy.mock.calls[0]
  expect(path).toBe('/api/batch')
  expect(init?.method).toBe('POST')
  const body = init?.body as FormData
  expect((body.get('file') as File).name).toBe('flows.csv')
  expect(body.has('format')).toBe(false)
})

test('missing columns (422) are named exactly once, with a retry button', async () => {
  mockFetch(
    {
      error: {
        code: 'VALIDATION_ERROR',
        message: 'File thiếu 2 cột: IN_BYTES, OUT_BYTES',
        details: [
          { field: 'IN_BYTES', issue: 'thiếu cột' },
          { field: 'OUT_BYTES', issue: 'thiếu cột' },
        ],
      },
    },
    422,
  )
  renderPage()

  await uploadCsv()

  expect(await screen.findByText('File thiếu 2 cột bắt buộc, chưa phân loại dòng nào.')).toBeInTheDocument()
  expect(screen.getByRole('alert').textContent?.match(/IN_BYTES/g)).toHaveLength(1)
  const missing = screen.getByRole('list', { name: 'Cột bị thiếu' })
  expect(within(missing).getAllByRole('listitem').map((item) => item.textContent)).toEqual(['IN_BYTES', 'OUT_BYTES'])
  expect(screen.getByRole('button', { name: 'Thử lại' })).toBeInTheDocument()
})

test('row-level 422 reasons still show as numbered lines', async () => {
  mockFetch(
    {
      error: {
        code: 'VALIDATION_ERROR',
        message: 'Hơn 50% dòng lỗi',
        details: [{ row: 2, reason: 'L7_PROTO phải ≤ 65535' }],
      },
    },
    422,
  )
  renderPage()

  await uploadCsv()

  expect(await screen.findByText('Dòng 3: L7_PROTO phải ≤ 65535')).toBeInTheDocument()
  expect(screen.queryByRole('list', { name: 'Cột bị thiếu' })).not.toBeInTheDocument()
})

test('the drop zone collapses once a file is chosen and still accepts another one', async () => {
  const fetchSpy = mockFetch(makeResponse())
  renderPage()
  expect(screen.queryByText(/Kéo-thả file CSV khác/)).not.toBeInTheDocument()

  await uploadCsv()
  await screen.findByText('Tóm tắt')
  expect(screen.getByText(/Kéo-thả file CSV khác/)).toBeInTheDocument()

  await uploadCsv('second.csv')
  expect(await screen.findByText('second.csv')).toBeInTheDocument()
  expect(fetchSpy).toHaveBeenCalledTimes(2)
})
