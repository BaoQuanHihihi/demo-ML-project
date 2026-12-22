import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { server } from '@/test/server'
import { ApiError, apiGet, apiPost } from './api'

describe('apiGet', () => {
  test('returns parsed JSON on success', async () => {
    server.use(http.get('*/api/ping', () => HttpResponse.json({ ok: true })))

    await expect(apiGet<{ ok: boolean }>('/api/ping')).resolves.toEqual({ ok: true })
  })

  test('throws ApiError built from the common error envelope', async () => {
    const details = [{ field: 'IN_BYTES', issue: 'phải ≥ 0', value: -5 }]
    server.use(
      http.get('*/api/bad', () =>
        HttpResponse.json(
          { error: { code: 'VALIDATION_ERROR', message: 'Dữ liệu đầu vào không hợp lệ', details } },
          { status: 422 },
        ),
      ),
    )

    const error = await apiGet('/api/bad').catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 422,
      code: 'VALIDATION_ERROR',
      message: 'Dữ liệu đầu vào không hợp lệ',
      details,
    })
  })

  test('falls back to a generic ApiError when the body is not the error envelope', async () => {
    server.use(http.get('*/api/html', () => new HttpResponse('<h1>oops</h1>', { status: 500 })))

    const error = await apiGet('/api/html').catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 500, code: 'HTTP_ERROR' })
  })

  test.each([502, 504])('treats an empty HTTP %i from the dev proxy as an unreachable backend', async (status) => {
    server.use(http.get('*/api/down', () => new HttpResponse('', { status })))

    const error = await apiGet('/api/down').catch((e: unknown) => e)

    expect(error).toMatchObject({ status, code: 'NETWORK_ERROR' })
  })

  test('maps a network failure to ApiError with code NETWORK_ERROR', async () => {
    server.use(http.get('*/api/down', () => HttpResponse.error()))

    const error = await apiGet('/api/down').catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 0, code: 'NETWORK_ERROR' })
  })
})

describe('apiPost', () => {
  test('sends the body as JSON and returns the parsed response', async () => {
    let received: unknown = null
    server.use(
      http.post('*/api/echo', async ({ request }) => {
        received = await request.json()
        expect(request.headers.get('content-type')).toBe('application/json')
        return HttpResponse.json({ ok: true })
      }),
    )

    await expect(apiPost<{ ok: boolean }>('/api/echo', { a: 1 })).resolves.toEqual({ ok: true })
    expect(received).toEqual({ a: 1 })
  })

  test('throws ApiError on a 422 envelope', async () => {
    server.use(
      http.post('*/api/echo', () =>
        HttpResponse.json(
          { error: { code: 'VALIDATION_ERROR', message: 'x', details: [] } },
          { status: 422 },
        ),
      ),
    )

    await expect(apiPost('/api/echo', {})).rejects.toMatchObject({ status: 422, code: 'VALIDATION_ERROR' })
  })
})
