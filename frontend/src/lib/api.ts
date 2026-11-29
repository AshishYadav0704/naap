import type {
  AskResponse, Customer, CustomerDetail, Lang, Meta, Order, ParseResponse, PreviousSet, Summary, TranscriptLine,
} from './types'

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, {
      ...init,
      headers: init?.body instanceof FormData ? init?.headers : { 'Content-Type': 'application/json', ...init?.headers },
    })
  } catch {
    throw new ApiError('Cannot reach the Naap server. Check that it is running.', 0)
  }
  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const body = await res.json()
      message = body?.detail?.message ?? body?.detail ?? message
    } catch { /* not JSON */ }
    throw new ApiError(String(message), res.status)
  }
  const type = res.headers.get('content-type') ?? ''
  return (type.includes('application/json') ? res.json() : res.blob()) as Promise<T>
}

export interface ParseContext {
  garment: string
  values: Record<string, number>
  last_field: string | null
  awaiting: string | null
  pending_save: boolean
  customer_id: number | null
  expected: string | null
  language: Lang
}

export interface NewOrder {
  customer: { id?: number; name?: string; spoken?: string; phone?: string }
  garment: string
  measurements: Record<string, number>
  delivery_date?: string | null
  price?: number | null
  advance?: number | null
  notes?: string | null
  transcript: TranscriptLine[]
  source: 'voice' | 'manual' | 'mixed'
}

export const api = {
  meta: () => request<Meta>('/api/meta'),
  summary: () => request<Summary>('/api/summary'),
  parse: (text: string, ctx: ParseContext) =>
    request<ParseResponse>('/api/parse', { method: 'POST', body: JSON.stringify({ text, ...ctx }) }),
  ask: (text: string, language: Lang) =>
    request<AskResponse>('/api/ask', { method: 'POST', body: JSON.stringify({ text, language }) }),
  stt: (audio: Blob, language: string) => {
    const form = new FormData()
    form.append('audio', audio, 'speech.wav')
    form.append('language', language)
    return request<{ text: string; language: string; provider: string; latency_ms: number }>('/api/stt', {
      method: 'POST', body: form,
    })
  },
  tts: (text: string, language: string) =>
    request<Blob>('/api/tts', { method: 'POST', body: JSON.stringify({ text, language }) }),
  customers: (q?: string) => request<Customer[]>(`/api/customers${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  customer: (id: number) => request<CustomerDetail>(`/api/customers/${id}`),
  latest: (id: number, garment: string) =>
    request<PreviousSet & { taken_at: string | null }>(`/api/customers/${id}/latest?garment=${garment}`),
  orders: () => request<Order[]>('/api/orders'),
  order: (id: number) => request<Order>(`/api/orders/${id}`),
  createOrder: (body: NewOrder) => request<Order>('/api/orders', { method: 'POST', body: JSON.stringify(body) }),
  updateOrder: (id: number, body: Partial<Pick<Order, 'status' | 'delivery_date' | 'price' | 'advance' | 'notes'>>) =>
    request<Order>(`/api/orders/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
}
