import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom'
import { expect, test } from 'vitest'
import { server } from '@/test/server'
import { AppShell } from './AppShell'

function renderShell() {
  server.use(http.get('*/api/health', () => HttpResponse.json({ status: 'ok', model_loaded: true })))
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/report']}>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/report" element={<Link to="/batch">sang hàng loạt</Link>} />
            <Route path="/batch" element={<p>trang hàng loạt</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

test('main is the scroll area and contains absolutely positioned sr-only text, so the header never scrolls away', () => {
  renderShell()

  // jsdom không tính bố cục: kiểm tra điều kiện CSS (vùng cuộn phải là containing block của `sr-only`).
  expect(screen.getByRole('main')).toHaveClass('relative', 'overflow-auto')
})

test('changing page starts at the top instead of keeping the previous scroll position', async () => {
  renderShell()
  screen.getByRole('main').scrollTop = 500

  await userEvent.click(screen.getByRole('link', { name: 'sang hàng loạt' }))

  expect(screen.getByRole('main').scrollTop).toBe(0)
})
