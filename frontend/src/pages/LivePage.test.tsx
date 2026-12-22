import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '@/App'
import { FakeEventSource } from '@/test/fakeEventSource'
import { makeFlow } from '@/test/liveFixtures'
import { errorBody, FEATURE_NAMES, makePrediction } from '@/test/predictFixtures'
import { LivePage } from './LivePage'

const FEATURES = Object.fromEntries(FEATURE_NAMES.map((name, i) => [name, i]))

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

function mockBackend(sample: () => Response = () => json(sampleBody())) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    if (input === '/api/predict') return json(makePrediction('DDoS'))
    if (String(input).startsWith('/api/samples/')) return sample()
    return json({ status: 'ok' })
  })
}

const sampleBody = () => ({ row_id: 1002, features: FEATURES, true_class: 'XSS', flow_count: 12 })

beforeEach(() => {
  FakeEventSource.instances = []
  vi.stubGlobal('EventSource', FakeEventSource)
  mockBackend()
})
afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

function renderWith(ui: React.ReactNode, path = '/live') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  )
}

const counters = () => screen.getByRole('region', { name: 'Số đếm' })
const alertList = () => screen.getByRole('list', { name: 'Cảnh báo mới nhất' })

async function startAndReceive() {
  renderWith(<LivePage />)
  await userEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
  act(() => {
    FakeEventSource.last.open()
    FakeEventSource.last.emit('flow', makeFlow(1, 'Benign'))
    FakeEventSource.last.emit('flow', makeFlow(2, 'DDoS', { truth: 'XSS' }))
    FakeEventSource.last.emit('flow', makeFlow(3, 'XSS'))
  })
  await screen.findByRole('list', { name: 'Cảnh báo mới nhất' })
}

test('/live is in the sidebar and always says it is a replay of the test split', () => {
  renderWith(<App />)

  expect(screen.getByRole('link', { name: 'Giám sát' })).toHaveAttribute('href', '/live')
  expect(screen.getByText('Phát lại mô phỏng từ tập test')).toBeInTheDocument()
  expect(FakeEventSource.instances).toHaveLength(0)
})

test('shows totals, alerts, accuracy, the timeline and per-class counts', async () => {
  await startAndReceive()

  expect(within(counters()).getByText('Tổng luồng').nextSibling).toHaveTextContent('3')
  expect(within(counters()).getByText('Cảnh báo').nextSibling).toHaveTextContent('2')
  expect(within(counters()).getByText('Tỷ lệ đúng').nextSibling).toHaveTextContent('66.7%')
  expect(within(counters()).getByText('Đang phát').nextSibling).toHaveTextContent('5 luồng/s')
  expect(within(alertList()).getAllByRole('button')).toHaveLength(2)
  expect(screen.getByRole('img', { name: /60 giây gần nhất/ })).toBeInTheDocument()
  const byClass = screen.getByRole('list', { name: 'Số luồng theo lớp dự đoán' })
  expect(within(byClass).getAllByRole('listitem')).toHaveLength(10)
})

test('pause and reset change the controls', async () => {
  await startAndReceive()

  await userEvent.click(screen.getByRole('button', { name: 'Tạm dừng' }))
  expect(within(counters()).getByText('Đang phát').nextSibling).toHaveTextContent('Tạm dừng')
  expect(FakeEventSource.last.readyState).toBe(FakeEventSource.CLOSED)

  await userEvent.click(screen.getByRole('button', { name: 'Đặt lại' }))
  expect(within(counters()).getByText('Tổng luồng').nextSibling).toHaveTextContent('0')
  expect(within(counters()).getByText('Tỷ lệ đúng').nextSibling).toHaveTextContent('—')
})

test('mode and rate are sent to the stream', async () => {
  renderWith(<LivePage />)
  await userEvent.click(screen.getByRole('combobox', { name: 'Chế độ' }))
  await userEvent.click(screen.getByRole('option', { name: 'Lưu lượng thực' }))
  await userEvent.click(screen.getByRole('combobox', { name: 'Tốc độ' }))
  await userEvent.click(screen.getByRole('option', { name: '50 luồng/s' }))

  await userEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))

  expect(FakeEventSource.last.url).toBe('/api/stream?mode=traffic&rate=50')
})

test('clicking an alert explains that test row, with its true label', async () => {
  const fetchSpy = mockBackend()
  await startAndReceive()

  await userEvent.click(within(alertList()).getByRole('button', { name: /DDoS/ }))

  const dialog = await screen.findByRole('dialog', { name: 'Chi tiết cảnh báo' })
  expect(await within(dialog).findByText(/mẫu test #1002/)).toBeInTheDocument()
  expect(within(dialog).getByText('(nhãn thật: XSS)')).toBeInTheDocument()
  expect(within(dialog).getByText(/Vì sao/)).toBeInTheDocument()
  expect(fetchSpy.mock.calls.map(([path]) => path)).toContain('/api/samples/1002')
  const predict = fetchSpy.mock.calls.find(([path]) => path === '/api/predict')!
  expect(JSON.parse(String(predict[1]?.body)).features).toEqual(FEATURES)
})

test('the alert list holds still while the pointer is on it, so a row can be clicked', async () => {
  await startAndReceive()

  await userEvent.hover(alertList())
  act(() => FakeEventSource.last.emit('flow', makeFlow(4, 'MITM')))
  await vi.waitFor(() => expect(within(counters()).getByText('Tổng luồng').nextSibling).toHaveTextContent('4'))

  expect(within(alertList()).queryByText('MITM')).not.toBeInTheDocument()
  expect(screen.getByText(/đang giữ danh sách/i)).toBeInTheDocument()

  await userEvent.unhover(alertList())
  expect(within(alertList()).getByText('MITM')).toBeInTheDocument()
})

const total = () => within(counters()).getByText('Tổng luồng').nextSibling

async function receive(seq: number, pred: 'MITM' | 'DoS', count: string) {
  act(() => FakeEventSource.last.emit('flow', makeFlow(seq, pred)))
  await vi.waitFor(() => expect(total()).toHaveTextContent(count))
}

test('the list also holds while tabbing from one alert to the next', async () => {
  await startAndReceive()
  within(alertList()).getAllByRole('button')[0].focus()
  await receive(4, 'MITM', '4')

  await userEvent.tab()

  expect(within(alertList()).getAllByRole('button')[1]).toHaveFocus()
  expect(within(alertList()).queryByText('MITM')).not.toBeInTheDocument()
  await userEvent.tab()
  expect(within(alertList()).getByText('MITM')).toBeInTheDocument()
})

test('moving the pointer away does not release a list that still has focus', async () => {
  await startAndReceive()
  within(alertList()).getAllByRole('button')[0].focus()
  await userEvent.hover(alertList())
  await receive(4, 'MITM', '4')

  await userEvent.unhover(alertList())

  expect(within(alertList()).queryByText('MITM')).not.toBeInTheDocument()
})

test('reset from the keyboard empties a held list, and new alerts show again', async () => {
  await startAndReceive()
  await userEvent.hover(alertList())
  screen.getByRole('button', { name: 'Đặt lại' }).focus()
  await userEvent.keyboard('{Enter}')

  expect(screen.getByText('Chưa có cảnh báo.')).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
  act(() => FakeEventSource.last.open())
  await receive(1, 'DoS', '1')
  expect(within(alertList()).getByText('DoS')).toBeInTheDocument()
})

test('a failed row lookup shows the error with a retry', async () => {
  let attempts = 0
  mockBackend(() => (++attempts === 1 ? json(errorBody('NOT_FOUND', 'Không có mẫu'), 404) : json(sampleBody())))
  await startAndReceive()
  await userEvent.click(within(alertList()).getByRole('button', { name: /DDoS/ }))
  const dialog = await screen.findByRole('dialog')

  await userEvent.click(await within(dialog).findByRole('button', { name: 'Thử lại' }))

  expect(await within(dialog).findByText(/Vì sao/)).toBeInTheDocument()
})

test('a dead backend is reported, and retry reconnects', async () => {
  renderWith(<LivePage />)
  await userEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))

  act(() => FakeEventSource.last.fail(FakeEventSource.CLOSED))

  expect(screen.getByText('Không kết nối được backend (:8000)')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Thử lại' }))
  expect(FakeEventSource.instances).toHaveLength(2)
})

test('the seed box takes digits only and is locked while streaming', async () => {
  renderWith(<LivePage />)
  const seed = screen.getByRole('textbox', { name: 'Seed' })

  await userEvent.type(seed, '-4e.2')
  expect(seed).toHaveValue('42')
  await userEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))

  expect(FakeEventSource.last.url).toBe('/api/stream?mode=balanced&rate=5&seed=42')
  expect(seed).toBeDisabled()
  await userEvent.click(screen.getByRole('button', { name: 'Tạm dừng' }))
  expect(seed).toBeEnabled()
})

test('a pasted seed is cleaned before it is cut to length', async () => {
  renderWith(<LivePage />)
  const seed = screen.getByRole('textbox', { name: 'Seed' })

  await userEvent.click(seed)
  await userEvent.paste(' 123456789')

  expect(seed).toHaveValue('123456789')
})

test('before streaming, the timeline says how to start; once flows arrive the hint is gone', async () => {
  renderWith(<LivePage />)
  expect(screen.getByText(/Chưa có luồng nào/)).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Bắt đầu' }))
  expect(screen.queryByText(/Chưa có luồng nào/)).not.toBeInTheDocument()
  expect(screen.getByText('Đang kết nối…')).toBeInTheDocument()

  act(() => FakeEventSource.last.open())
  await receive(1, 'DoS', '1')
  expect(screen.queryByText('Đang kết nối…')).not.toBeInTheDocument()
})

test('each class shows its share of the flows so far next to its count', async () => {
  await startAndReceive()

  const rows = within(screen.getByRole('list', { name: 'Số luồng theo lớp dự đoán' })).getAllByRole('listitem')
  const row = (name: string) => rows.find((item) => within(item).queryByText(name))!

  expect(row('DDoS')).toHaveTextContent('33.3%')
  expect(row('MITM')).toHaveTextContent('0.0%')
})
