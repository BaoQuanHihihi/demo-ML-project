import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, test } from 'vitest'
import { server } from '@/test/server'
import { Header } from './Header'

function renderHeader() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/predict']}>
        <Header />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('Header model status', () => {
  test('shows the ready state when /api/health reports the model loaded', async () => {
    server.use(
      http.get('*/api/health', () =>
        HttpResponse.json({
          status: 'ok',
          model_loaded: true,
          model: 'lightgbm-33',
          best_iteration: 139,
          n_features: 33,
        }),
      ),
    )

    renderHeader()

    expect(await screen.findByText('LightGBM · 33 đặc trưng')).toBeInTheDocument()
  })

  test('shows the not-loaded state with guidance when the backend answers 503', async () => {
    server.use(
      http.get('*/api/health', () =>
        HttpResponse.json(
          { error: { code: 'MODEL_NOT_READY', message: 'Model chưa được nạp xong', details: null } },
          { status: 503 },
        ),
      ),
    )

    renderHeader()

    expect(await screen.findByText('Chưa nạp model')).toBeInTheDocument()
    expect(screen.getByText(/backend\/models\/README\.md/)).toBeInTheDocument()
  })

  test('shows the page title for the current route', async () => {
    server.use(http.get('*/api/health', () => HttpResponse.error()))

    renderHeader()

    expect(await screen.findByRole('heading', { name: 'Mẫu đơn lẻ' })).toBeInTheDocument()
  })
})
