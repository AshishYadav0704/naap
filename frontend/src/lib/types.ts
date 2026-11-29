export type Lang = 'hi' | 'en'
export type Status = 'measured' | 'cutting' | 'stitching' | 'ready' | 'delivered'

export interface FieldMeta { key: string; en: string; hi: string; min: number; max: number }
export interface GarmentMeta { key: string; en: string; hi: string; fields: FieldMeta[] }

export interface ProviderInfo {
  id: string
  label: string
  model?: string | null
  runs_on: 'browser' | 'server' | 'cloud'
  calls: number
  failures: number
  last_latency_ms?: number | null
  last_error?: string | null
}

export interface Meta {
  version: string
  garments: GarmentMeta[]
  fields: Record<string, { en: string; hi: string }>
  statuses: Status[]
  providers: { stt: ProviderInfo; llm: ProviderInfo; tts: ProviderInfo; keys_configured: Record<string, boolean> }
}

export interface Flag {
  code: 'range' | 'history' | 'extra' | 'converted'
  severity: 'warn' | 'info'
  message: string
  suggestion?: number
  previous?: number
  previous_date?: string
}

export interface ParseAction {
  type: string
  field?: string
  value?: number
  text?: string
  evidence?: string
  flags?: Flag[]
  data?: {
    match?: Customer
    candidates?: Customer[]
    spoken?: string
    is_new?: boolean
    needs_confirmation?: boolean
    correction?: boolean
    assigned_by?: string
    source?: string
    tags?: string[]
  }
}

export interface PreviousSet { garment: string; values: Record<string, number>; taken_at: string }

export interface ParseResponse {
  transcript: string
  actions: ParseAction[]
  unparsed: string[]
  reply: string
  next_field: string | null
  engine: string
  garment: string
  previous: PreviousSet | null
}

export interface Customer {
  id: number
  name: string
  name_spoken?: string | null
  phone?: string | null
  created_at: string
  last_measured?: string | null
  order_count?: number
  score?: number
}

export interface TranscriptLine { text: string; at?: string | null; engine?: string | null }

export interface MeasurementSet {
  id: number
  customer_id: number
  garment: string
  values: Record<string, number>
  unit: string
  source: string
  transcript: TranscriptLine[]
  taken_at: string
}

export interface Order {
  id: number
  code: string
  customer_id: number
  measurement_set_id: number | null
  garment: string
  status: Status
  delivery_date: string | null
  price: number | null
  advance: number | null
  notes: string | null
  created_at: string
  updated_at: string
  customer_name?: string
  customer_phone?: string | null
  customer_spoken?: string | null
  measurements?: MeasurementSet | null
}

export interface CustomerDetail extends Customer {
  measurements: MeasurementSet[]
  orders: Order[]
}

export interface Summary {
  open: number
  by_status: Record<string, number>
  overdue: number
  due_today: number
  delivered_today: number
  customers: number
  today: string
}

export interface AskResponse {
  intent: 'due' | 'overdue' | 'count' | 'open_customer' | 'new_measurement' | 'not_found' | 'unknown'
  reply: string
  order_ids?: number[]
  customer_id?: number
}
