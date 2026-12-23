import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { makeReport } from '@/test/reportFixtures'
import { server } from '@/test/server'
import type { ReportResponse } from '@/features/report/types'
import { ReportPage } from './ReportPage'

function renderPage(report: ReportResponse = makeReport()) {
  server.use(http.get('*/api/report', () => HttpResponse.json(report)))
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <ReportPage />
    </QueryClientProvider>,
  )
}

function rowTexts(table: HTMLElement): (string | null)[][] {
  return within(table)
    .getAllByRole('row')
    .map((row) => [...row.children].map((cell) => cell.textContent))
}

describe('ReportPage', () => {
  test('shows a skeleton, then the test headline and the validation score', async () => {
    renderPage()

    expect(screen.getByLabelText('Đang tải kết quả')).toBeInTheDocument()
    const cards = await screen.findByRole('region', { name: 'Chỉ số mô hình' })
    expect(within(cards).getByText('0.5099')).toBeInTheDocument()
    expect(within(cards).getAllByText('5 seed cho cùng kết quả')).toHaveLength(2)
    expect(within(cards).getByText(/luôn đoán lớp đông nhất: 0\.0421/)).toBeInTheDocument()
    expect(within(cards).getByText('0.4654')).toBeInTheDocument()
    expect(within(cards).getByText('0.5128')).toBeInTheDocument()
    expect(within(cards).getByText('33')).toBeInTheDocument()
  })

  test('shows the spread when seeds differ', async () => {
    const { headline } = makeReport()
    renderPage(makeReport({ headline: { ...headline, macro_f1: { mean: 0.5, std: 0.002 } } }))

    const cards = await screen.findByRole('region', { name: 'Chỉ số mô hình' })
    expect(within(cards).getByText('± 0.0020 qua 5 seed')).toBeInTheDocument()
  })

  test('has no scroll area of its own, so card borders are not clipped', async () => {
    const { container } = renderPage()

    await screen.findByRole('region', { name: 'Chỉ số mô hình' })
    // Khung cuộn là `main` của AppShell (xem AppShell.test.tsx); viền thẻ (ring) nằm trong padding của nó.
    expect(container.querySelector('.overflow-y-auto')).toBeNull()
  })

  test('compares 33 features with top-8 for logistic regression only', async () => {
    renderPage()

    const table = await screen.findByRole('table', { name: 'Macro-F1 khi bỏ bớt đặc trưng' })
    expect(rowTexts(table)).toEqual([
      ['Model', '33 đặc trưng', 'Top-8', 'Δ (8 − 33)'],
      ['Logistic regression', '0.5099', '0.3037', '\u22120.2062'],
    ])
    expect(screen.getByText(/L7_PROTO, TCP_WIN_MAX_OUT/)).toBeInTheDocument()
  })

  test('describes the preprocessing and solver, and says every seed gives the same model', async () => {
    renderPage()

    const title = await screen.findByRole('heading', { name: 'Cấu hình Logistic regression đang chạy' })
    expect(title).toBeInTheDocument()
    expect(screen.getByText('log1p cả 33 đặc trưng → StandardScaler')).toBeInTheDocument()
    expect(screen.getByText('softmax 10 lớp, phạt L2 với C = 10')).toBeInTheDocument()
    expect(screen.getByText('lbfgs, hội tụ sau 314 vòng (tối đa 1,000)')).toBeInTheDocument()
    expect(screen.getByText(/5 seed cho ra cùng một kết quả; demo chạy seed 0/)).toBeInTheDocument()
  })

  test('never mentions LightGBM', async () => {
    const { container } = renderPage()

    await screen.findByRole('region', { name: 'Chỉ số mô hình' })
    expect(container).not.toHaveTextContent(/LightGBM|TreeSHAP|boosting/i)
  })

  test('highlights classes with F1 below 0.8 and warns about the tiny Backdoor support', async () => {
    renderPage()

    const table = await screen.findByRole('table', { name: 'F1 và recall từng lớp' })
    const backdoor = rowTexts(table).find(([name]) => name === 'Backdoor')
    expect(rowTexts(table)[0]).toEqual(['Lớp', 'Số dòng test', 'F1 (33)', 'F1 (top-8)', 'Recall (33)', 'Recall (top-8)'])
    expect(backdoor).toEqual(['Backdoor', '24', '0.1429 (dưới 0.8)', '0.0000 (dưới 0.8)', '0.0833', '0.0000'])
    expect(within(table).getByText('0.1429').closest('td')).toHaveClass('bg-warning-surface')
    expect(within(table).getByText('0.0833').closest('td')).not.toHaveClass('bg-warning-surface')
    expect(within(table).getAllByText('0.9500')[0].closest('td')).not.toHaveClass('bg-warning-surface')
    expect(screen.getByText(/Backdoor chỉ có 24 dòng trong tập test/)).toBeInTheDocument()
  })

  test('shows the confusion matrix of the deployed model', async () => {
    renderPage()

    expect(await screen.findByText('Confusion matrix của model đang chạy (tập test)')).toBeInTheDocument()
    const matrix = screen.getByRole('table', { name: 'Confusion matrix (dòng)' })
    expect(within(matrix).getAllByText('10')).toHaveLength(10)
  })

  test('orders SHAP bars by rank, with the class each feature weighs most on', async () => {
    renderPage()

    const list = await screen.findByRole('list', { name: 'mean |SHAP| từng đặc trưng' })
    expect(within(list).getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'OUT_PKTS|SHAP| 2.042Hệ số mạnh nhất MITM+3.88',
      'IN_BYTES|SHAP| 1.093Hệ số mạnh nhất DDoS\u22121.99',
    ])
  })

  test('names the source run and the size of the test split', async () => {
    renderPage()

    expect(await screen.findByText(/Nguồn: ML-project-20261/)).toHaveTextContent(
      /runs\/logreg\/run-full.*16,940,496 dòng.*còn 1,038,096 dòng.*tập test có 207,620 dòng/,
    )
  })

  test('shows an error alert when the backend is down', async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    server.use(http.get('*/api/report', () => HttpResponse.error()))

    render(
      <QueryClientProvider client={client}>
        <ReportPage />
      </QueryClientProvider>,
    )

    expect(await screen.findByText('Không kết nối được backend (:8000)')).toBeInTheDocument()
  })
})
