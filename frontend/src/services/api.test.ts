import { afterEach, describe, expect, it, vi } from 'vitest'
import { APIError, api } from './api'

afterEach(() => vi.restoreAllMocks())

describe('API client', () => {
  it('returns validated JSON from a successful response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({ status: 'ok' }) }))
    await expect(api<{ status: string }>('/health', { auth: false })).resolves.toEqual({ status: 'ok' })
  })

  it('exposes an API error message without treating it as success', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422, json: async () => ({ detail: 'Input is invalid' }) }))
    await expect(api('/bad-request', { auth: false })).rejects.toEqual(new APIError(422, 'Input is invalid'))
  })

  it('lets the browser set the multipart content type for document uploads', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 201, json: async () => ({ id: 'doc-1' }) })
    vi.stubGlobal('fetch', fetchMock)
    const body = new FormData()
    body.append('file', new Blob(['notes']), 'notes.txt')
    await api('/tutor/documents', { method: 'POST', body })
    expect(new Headers(fetchMock.mock.calls[0][1]?.headers).has('Content-Type')).toBe(false)
  })
})
