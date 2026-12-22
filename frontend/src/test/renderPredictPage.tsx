import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { PredictPage } from '@/pages/PredictPage'

export function renderPredictPage() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  const user = userEvent.setup()
  const view = render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/predict']}>
        <PredictPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return { user, ...view }
}
