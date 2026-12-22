import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import type { BatchResponse, BatchRow } from '@/features/batch/types'
import { CLASS_NAMES, type ClassName } from '@/lib/classColors'
import { errorBody, FEATURE_NAMES, makeExplanation, makePrediction, META } from '@/test/predictFixtures'
import { BatchPage } from './BatchPage'

function makeRow(n: number, pred: ClassName, truth: ClassName): BatchRow {
  const probabilities = CLASS_NAMES.map((name) => (name === pred ? 0.91 : 0.01))
  return { row: n, pred_class: pred, confidence: 0.91, true_class: truth, probabilities, features: FEATURE_NAMES.map((_, i) => n * 100 + i) }
}

const RESPONSE: BatchResponse = {
  n_rows: 3,
  n_valid: 3,
  n_rejected: 0,
  rejected: [],
  elapsed_ms: 5,
  class_distribution: { DDoS: 2, XSS: 1 },
  metrics: null,
  rows: [makeRow(0, 'DDoS', 'DDoS'), makeRow(1, 'XSS', 'DDoS'), makeRow(2, 'DDoS', 'Benign')],
}
const LABELLED: BatchResponse = {
  ...RESPONSE,
  metrics: {
    has_labels: true,
    accuracy: 0.3333,
    macro_f1: 0.2,
    per_class: [],
    confusion_matrix: { labels: [...CLASS_NAMES], counts: CLASS_NAMES.map(() => CLASS_NAMES.map(() => 0)) },
  },
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

/** Trả lời theo đường dẫn; `predict` nhận body đã gửi. */
function mockBackend(predict: (body: { explain_class: ClassName | null }) => Response) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    if (input === '/api/batch') return json(LABELLED)
    if (input === '/api/meta') return json(META)
    return predict(JSON.parse(String(init?.body)))
  })
}

async function renderResults() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <BatchPage />
    </QueryClientProvider>,
  )
  const file = new File(['L7_PROTO\n1\n'], 'flows.csv', { type: 'text/csv' })
  await userEvent.upload(screen.getByLabelText(/Kéo-thả file CSV/), file)
  return screen.findByRole('table', { name: 'Kết quả từng dòng' })
}

const bodyRows = (table: HTMLElement) => within(table).getAllByRole('row').slice(1)

async function chooseClass(name: string) {
  await userEvent.click(screen.getByRole('combobox', { name: 'Lớp dự đoán' }))
  await userEvent.click(screen.getByRole('option', { name }))
}

afterEach(() => vi.restoreAllMocks())

test('filters by predicted class, together with "chỉ dòng sai"', async () => {
  mockBackend(() => json(makePrediction('XSS')))
  const table = await renderResults()

  await chooseClass('DDoS')
  expect(bodyRows(table)).toHaveLength(2)

  await userEvent.click(screen.getByRole('checkbox', { name: 'Chỉ dòng sai' }))
  expect(bodyRows(table)).toHaveLength(1)
  expect(screen.getByText('1–1 / 1 dòng')).toBeInTheDocument()

  await chooseClass('Mọi lớp')
  expect(bodyRows(table)).toHaveLength(2)
})

test('offers only the predicted classes present in the file', async () => {
  mockBackend(() => json(makePrediction('XSS')))
  await renderResults()

  await userEvent.click(screen.getByRole('combobox', { name: 'Lớp dự đoán' }))

  expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['Mọi lớp', 'XSS', 'DDoS'])
})

test('downloads every row, whatever the current filter', async () => {
  let blob: Blob | undefined
  Object.assign(URL, { createObjectURL: (b: Blob) => ((blob = b), 'blob:x'), revokeObjectURL: () => {} })
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
  mockBackend(() => json(makePrediction('XSS')))
  await renderResults()
  await chooseClass('XSS')

  await userEvent.click(screen.getByRole('button', { name: 'Tải CSV kết quả' }))

  expect((await blob!.text()).trim().split('\n')).toHaveLength(4)
})

test('clicking a row explains that row with its 33 values named from /api/meta', async () => {
  const fetchSpy = mockBackend(() => json(makePrediction('XSS')))
  const table = await renderResults()

  await userEvent.click(within(bodyRows(table)[1]).getByText('XSS'))

  const dialog = await screen.findByRole('dialog', { name: 'Chi tiết dòng 2' })
  expect(await within(dialog).findByText('(nhãn thật: DDoS)')).toBeInTheDocument()
  expect(within(dialog).getByText(/Vì sao/)).toBeInTheDocument()
  expect(within(dialog).queryByText(/mẫu test/)).not.toBeInTheDocument()
  const call = fetchSpy.mock.calls.find(([path]) => path === '/api/predict')!
  const sent = JSON.parse(String(call[1]?.body))
  expect(sent.features).toEqual(Object.fromEntries(FEATURE_NAMES.map((name, i) => [name, 100 + i])))
})

test('the row number is a button, so the detail opens from the keyboard and closes with Escape', async () => {
  mockBackend(() => json(makePrediction('DDoS')))
  await renderResults()

  screen.getByRole('button', { name: 'Xem chi tiết dòng 1' }).focus()
  await userEvent.keyboard('{Enter}')
  expect(await screen.findByRole('dialog', { name: 'Chi tiết dòng 1' })).toBeInTheDocument()

  await userEvent.keyboard('{Escape}')
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('choosing another class in the detail asks for its explanation', async () => {
  const asked: (ClassName | null)[] = []
  mockBackend(({ explain_class: cls }) => {
    asked.push(cls)
    return json(makePrediction('XSS', { explanation: makeExplanation(cls ?? 'XSS') }))
  })
  const table = await renderResults()
  await userEvent.click(within(bodyRows(table)[1]).getByText('XSS'))
  const dialog = await screen.findByRole('dialog')

  await userEvent.click(await within(dialog).findByRole('combobox', { name: /Giải thích cho lớp/ }))
  await userEvent.click(screen.getByRole('option', { name: /DDoS/ }))

  await vi.waitFor(() => expect(asked).toEqual([null, 'DDoS']))
})

test('a failed detail request shows the error with a retry button', async () => {
  let attempts = 0
  mockBackend(() =>
    ++attempts === 1 ? json(errorBody('INTERNAL_ERROR', 'Lỗi máy chủ'), 500) : json(makePrediction('DDoS')),
  )
  const table = await renderResults()
  await userEvent.click(within(bodyRows(table)[0]).getByRole('button', { name: 'Xem chi tiết dòng 1' }))
  const dialog = await screen.findByRole('dialog')

  await userEvent.click(await within(dialog).findByRole('button', { name: 'Thử lại' }))

  expect(await within(dialog).findByText(/Vì sao/)).toBeInTheDocument()
})
