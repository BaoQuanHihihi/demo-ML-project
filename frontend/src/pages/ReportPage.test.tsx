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
  test('shows a skeleton, then the 5-seed headline and the score of the deployed seed', async () => {
    renderPage()

    expect(screen.getByLabelText('Đang tải kết quả')).toBeInTheDocument()
    const cards = await screen.findByRole('region', { name: 'Chỉ số mô hình' })
    expect(within(cards).getByText('0.7682')).toBeInTheDocument()
    expect(within(cards).getByText(/± 0\.0020 qua 5 seed/)).toBeInTheDocument()
    expect(within(cards).getByText(/luôn đoán lớp đông nhất: 0\.0421/)).toBeInTheDocument()
    expect(within(cards).getByText('0.7619')).toBeInTheDocument()
    expect(within(cards).getByText('0.7693')).toBeInTheDocument()
    expect(within(cards).getByText(/seed 1/)).toBeInTheDocument()
    expect(within(cards).getByText('33')).toBeInTheDocument()
  })

  test('the scroll area contains its absolutely positioned sr-only text, so the app shell never scrolls away', async () => {
    renderPage()

    const cards = await screen.findByRole('region', { name: 'Chỉ số mô hình' })
    // jsdom không tính bố cục: kiểm tra điều kiện CSS (vùng cuộn phải là containing block của `sr-only`).
    expect(cards.parentElement).toHaveClass('relative', 'overflow-y-auto')
  })

  test('compares every model at 33 features and top-8, with the difference', async () => {
    renderPage()

    const table = await screen.findByRole('table', { name: 'Macro-F1 theo model và số đặc trưng' })
    expect(rowTexts(table)).toEqual([
      ['Model', '33 đặc trưng', 'Top-8', 'Δ (8 − 33)'],
      ['LightGBM', '0.7682 ± 0.0020', '0.7482 ± 0.0026', '\u22120.0200'],
      ['Logistic regression', '0.5099 ± 0.0000', '0.3037 ± 0.0000', '\u22120.2062'],
    ])
    expect(screen.getByText(/L7_PROTO, TCP_WIN_MAX_OUT/)).toBeInTheDocument()
  })

  test('lists each training seed and marks the one the demo runs', async () => {
    renderPage()

    const table = await screen.findByRole('table', { name: 'Kết quả từng seed' })
    expect(rowTexts(table)).toEqual([
      ['Seed', 'Số vòng boosting', 'Macro-F1 (val)', 'Macro-F1 (test)'],
      ['0', '139', '0.7902', '0.7707'],
      ['1 (đang chạy)', '96', '0.7895', '0.7693'],
    ])
  })

  test('highlights classes with F1 below 0.8 and warns about the tiny Backdoor support', async () => {
    renderPage()

    const table = await screen.findByRole('table', { name: 'F1 và recall từng lớp' })
    const backdoor = rowTexts(table).find(([name]) => name === 'Backdoor')
    expect(rowTexts(table)[0]).toEqual(['Lớp', 'Số dòng test', 'F1 (33)', 'F1 (top-8)', 'Recall (33)', 'Recall (top-8)'])
    expect(backdoor?.map((text) => text?.split(' ')[0])).toEqual(['Backdoor', '24', '0.6511', '0.5491', '0.5750', '0.4417'])
    expect(within(table).getByText('0.6511').closest('td')).toHaveClass('bg-amber-100')
    expect(within(table).getByText('0.5750').closest('td')).not.toHaveClass('bg-amber-100')
    expect(within(table).getAllByText('0.9500')[0].closest('td')).not.toHaveClass('bg-amber-100')
    expect(screen.getByText(/Backdoor chỉ có 24 dòng trong tập test/)).toBeInTheDocument()
  })

  test('shows the confusion matrix of the deployed seed', async () => {
    renderPage()

    expect(await screen.findByText('Confusion matrix của model đang chạy (tập test, seed 1)')).toBeInTheDocument()
    const matrix = screen.getByRole('table', { name: 'Confusion matrix (dòng)' })
    expect(within(matrix).getAllByText('10')).toHaveLength(10)
  })

  test('says the k-curve is validation data from an earlier run, and reads out its points', async () => {
    renderPage()

    const chart = await screen.findByRole('img', { name: /Macro-F1 theo số đặc trưng k/ })
    expect(chart).toHaveAccessibleName(/đánh dấu k = 8.*k = 3: 0\.5288, k = 8: 0\.7762, k = 33: 0\.7853/)
    expect(screen.getByText(/tập validation, không phải tập test/)).toHaveTextContent(/một lần huấn luyện LightGBM trước đó/)
  })

  test('orders SHAP bars by rank and says which run they come from', async () => {
    renderPage()

    const list = await screen.findByRole('list', { name: 'mean |SHAP| từng đặc trưng' })
    expect(within(list).getAllByRole('listitem').map((item) => item.textContent)).toEqual([
      'L7_PROTO|SHAP| 0.503Gain 4.1%',
      'IN_BYTES|SHAP| 0.200Gain 12.5%',
    ])
    expect(screen.getByText(/run-shap\/shap_ranking\.csv/)).toBeInTheDocument()
  })

  test('names the source run and the size of the test split', async () => {
    renderPage()

    expect(await screen.findByText(/Nguồn: ML-project-20261/)).toHaveTextContent(
      /runs\/lgbm\/run-full.*16,940,496 dòng.*còn 1,038,096 dòng.*tập test có 207,620 dòng/,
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
