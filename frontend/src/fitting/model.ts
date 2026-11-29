import type { NewOrder } from '../lib/api'
import { inches, rupees, dateLabel } from '../lib/format'
import type { Customer, Flag, GarmentMeta, Lang, Meta, ParseResponse, PreviousSet } from '../lib/types'

export interface Entry {
  value: number
  source: 'voice' | 'keypad' | 'llm' | 'previous'
  heard?: string
  flags: Flag[]
  confirmed?: boolean
}

export type ChipKind = 'value' | 'warn' | 'customer' | 'garment' | 'detail' | 'note' | 'command' | 'none'
export interface Chip { kind: ChipKind; label: string }

export interface LogLine {
  id: number
  heard: string
  engine: string
  chips: Chip[]
  reply: string
  at: string
}

export interface FittingCustomer {
  id?: number
  name: string
  spoken?: string | null
  phone?: string | null
  isNew?: boolean
}

export interface Fitting {
  customer: FittingCustomer | null
  candidates: Customer[]
  garment: string
  values: Record<string, Entry>
  lastField: string | null
  awaiting: string | null
  pendingSave: boolean
  focus: string | null
  skipped: string[]
  delivery: string | null
  price: number | null
  advance: number | null
  notes: string[]
  tags: string[]
  previous: PreviousSet | null
  log: LogLine[]
  undo: { field: string; prev: Entry | null }[]
  lastRead: { field: string; value: number; seq: number } | null
}

export type Effect =
  | { type: 'chime'; kind: 'ok' | 'warn' }
  | { type: 'save' }
  | { type: 'pause' }
  | { type: 'speak'; text: string }

export function emptyFitting(garment = 'blouse'): Fitting {
  return {
    customer: null, candidates: [], garment, values: {}, lastField: null, awaiting: null, pendingSave: false,
    focus: null, skipped: [], delivery: null, price: null, advance: null, notes: [], tags: [], previous: null,
    log: [], undo: [], lastRead: null,
  }
}

export function garmentOf(meta: Meta | null, key: string): GarmentMeta | undefined {
  return meta?.garments.find((g) => g.key === key)
}

export function fieldLabel(meta: Meta | null, key: string, lang: Lang): string {
  const f = meta?.fields[key]
  if (!f) return key
  return lang === 'hi' ? f.hi : f.en
}

export function orderedFields(f: Fitting, meta: Meta | null): string[] {
  const g = garmentOf(meta, f.garment)
  const base = g ? g.fields.map((x) => x.key) : []
  const extras = Object.keys(f.values).filter((k) => !base.includes(k))
  return [...base, ...extras]
}

/** The field the screen asks for next: a tapped/asked field first, then the checklist. */
export function expectedField(f: Fitting, meta: Meta | null): string | null {
  if (f.awaiting) return f.awaiting
  if (f.focus && !f.values[f.focus]) return f.focus
  const g = garmentOf(meta, f.garment)
  if (!g) return null
  const order = g.fields.map((x) => x.key)
  return order.find((k) => !f.values[k] && !f.skipped.includes(k)) ?? order.find((k) => !f.values[k]) ?? null
}

export function plainValues(f: Fitting): Record<string, number> {
  return Object.fromEntries(Object.entries(f.values).map(([k, e]) => [k, e.value]))
}

/** Same checks the server makes, for numbers typed on the keypad. */
export function localFlags(meta: Meta | null, garment: string, field: string, value: number, previous: PreviousSet | null): Flag[] {
  const flags: Flag[] = []
  const g = garmentOf(meta, garment)
  const fm = g?.fields.find((x) => x.key === field)
  if (fm && (value < fm.min || value > fm.max)) {
    flags.push({ code: 'range', severity: 'warn', message: `${fm.en} ${value} in is outside the usual ${fm.min}–${fm.max} in` })
  }
  const old = previous?.garment === garment ? previous.values[field] : undefined
  if (old !== undefined && Math.abs(value - old) >= Math.max(1.5, 0.06 * old)) {
    flags.push({ code: 'history', severity: 'warn', previous: old, previous_date: previous?.taken_at, message: `Last time ${old} in (${previous?.taken_at})` })
  }
  return flags
}

let seq = 1

/** Apply the server's understanding of one utterance. Pure: returns the new state and side effects. */
export function applyParse(f: Fitting, r: ParseResponse, engine: string, meta: Meta | null, lang: Lang): { next: Fitting; effects: Effect[] } {
  const next: Fitting = { ...f, values: { ...f.values }, undo: [...f.undo], skipped: [...f.skipped], notes: [...f.notes], tags: [...f.tags] }
  const effects: Effect[] = []
  const chips: Chip[] = []
  let warned = false
  let wrote = false
  const say = (hi: string, en: string) => (lang === 'hi' ? hi : en)

  for (const a of r.actions) {
    switch (a.type) {
      case 'set_customer': {
        const match = a.data?.match
        if (match) {
          next.customer = { id: match.id, name: match.name, spoken: match.name_spoken, phone: match.phone }
          next.candidates = []
        } else {
          next.customer = { name: a.text ?? '', spoken: a.data?.spoken ?? a.text, phone: next.customer?.phone ?? null, isNew: true }
          next.candidates = (a.data?.candidates ?? []).filter((c) => (c.score ?? 0) >= 0.6)
        }
        next.previous = r.previous
        chips.push({ kind: 'customer', label: next.customer.spoken || next.customer.name })
        break
      }
      case 'set_garment':
        if (a.text) {
          next.garment = a.text
          next.previous = r.previous
          chips.push({ kind: 'garment', label: fieldGarmentLabel(meta, a.text, lang) })
        }
        break
      case 'set_phone':
        next.customer = { ...(next.customer ?? { name: '', isNew: true }), phone: a.text ?? null }
        chips.push({ kind: 'detail', label: `📞 ${a.text}` })
        break
      case 'set_measurement': {
        if (!a.field || a.value === undefined) break
        const flags = a.flags ?? []
        next.undo.push({ field: a.field, prev: next.values[a.field] ?? null })
        next.values[a.field] = {
          value: a.value,
          source: a.data?.source === 'llm' ? 'llm' : 'voice',
          heard: a.evidence ?? r.transcript,
          flags,
        }
        next.lastField = a.field
        next.lastRead = { field: a.field, value: a.value, seq: seq++ }
        next.skipped = next.skipped.filter((k) => k !== a.field)
        if (next.focus === a.field) next.focus = null
        const needs = !!a.data?.needs_confirmation
        if (needs) {
          next.awaiting = a.field
          warned = true
        } else if (next.awaiting === a.field) {
          next.awaiting = null
        }
        wrote = true
        chips.push({ kind: needs ? 'warn' : 'value', label: `${fieldLabel(meta, a.field, lang)} ${inches(a.value)}` })
        break
      }
      case 'focus_field':
        if (a.field) {
          next.focus = a.field
          chips.push({ kind: 'command', label: say(`${fieldLabel(meta, a.field, lang)} दोबारा`, `Redo ${fieldLabel(meta, a.field, lang)}`) })
        }
        break
      case 'set_delivery':
        next.delivery = a.text ?? null
        chips.push({ kind: 'detail', label: say(`डिलीवरी ${dateLabel(a.text, lang)}`, `Delivery ${dateLabel(a.text, lang)}`) })
        break
      case 'set_price':
        next.price = a.value ?? null
        chips.push({ kind: 'detail', label: say(`दाम ${rupees(a.value)}`, `Price ${rupees(a.value)}`) })
        break
      case 'set_advance':
        next.advance = a.value ?? null
        chips.push({ kind: 'detail', label: say(`एडवांस ${rupees(a.value)}`, `Advance ${rupees(a.value)}`) })
        break
      case 'add_note':
        if (a.text) next.notes.push(a.text)
        if (a.data?.tags) next.tags.push(...a.data.tags)
        chips.push({ kind: 'note', label: say('नोट', 'Note') + `: ${a.text}` })
        break
      case 'undo': {
        const last = next.undo.pop()
        if (last) {
          if (last.prev) next.values[last.field] = last.prev
          else delete next.values[last.field]
          if (next.awaiting === last.field) next.awaiting = null
          next.focus = last.prev ? null : last.field
          chips.push({ kind: 'command', label: say(`${fieldLabel(meta, last.field, lang)} हटाया`, `Removed ${fieldLabel(meta, last.field, lang)}`) })
        }
        break
      }
      case 'readback':
        chips.push({ kind: 'command', label: say('पढ़कर सुनाया', 'Read back') })
        break
      case 'save':
        next.pendingSave = true
        chips.push({ kind: 'command', label: say('सेव करें?', 'Save?') })
        break
      case 'confirm':
        if (next.pendingSave) {
          effects.push({ type: 'save' })
          chips.push({ kind: 'command', label: say('हाँ, सेव', 'Yes, save') })
        } else if (next.awaiting) {
          const fld = next.awaiting
          const e = next.values[fld]
          if (e) next.values[fld] = { ...e, confirmed: true }
          next.awaiting = null
          chips.push({ kind: 'value', label: say(`${fieldLabel(meta, fld, lang)} सही`, `${fieldLabel(meta, fld, lang)} confirmed`) })
          effects.push({ type: 'speak', text: say('ठीक है', 'Okay') })
        }
        break
      case 'reject':
        if (next.pendingSave) {
          next.pendingSave = false
          chips.push({ kind: 'command', label: say('अभी नहीं', 'Not yet') })
        } else if (next.awaiting) {
          const fld = next.awaiting
          delete next.values[fld]
          next.awaiting = null
          next.focus = fld
          chips.push({ kind: 'command', label: say(`${fieldLabel(meta, fld, lang)} फिर से`, `${fieldLabel(meta, fld, lang)} again`) })
          effects.push({ type: 'speak', text: say(`${fieldLabel(meta, fld, lang)} फिर से बोलिए`, `Say ${fieldLabel(meta, fld, lang)} again`) })
        } else if (next.lastField && next.values[next.lastField]) {
          const fld = next.lastField
          next.undo.push({ field: fld, prev: next.values[fld] })
          delete next.values[fld]
          next.focus = fld
          chips.push({ kind: 'command', label: say(`${fieldLabel(meta, fld, lang)} हटाया`, `Cleared ${fieldLabel(meta, fld, lang)}`) })
          effects.push({ type: 'speak', text: say(`${fieldLabel(meta, fld, lang)} फिर से बोलिए`, `Say ${fieldLabel(meta, fld, lang)} again`) })
        }
        break
      case 'skip': {
        const cur = expectedField(next, meta)
        if (cur) {
          next.skipped.push(cur)
          if (next.focus === cur) next.focus = null
          chips.push({ kind: 'command', label: say(`${fieldLabel(meta, cur, lang)} छोड़ा`, `Skipped ${fieldLabel(meta, cur, lang)}`) })
        }
        break
      }
      case 'pause':
        effects.push({ type: 'pause' })
        chips.push({ kind: 'command', label: say('रुका', 'Paused') })
        break
      case 'new_order':
        if (Object.keys(next.values).length === 0) {
          next.customer = null
          next.candidates = []
          next.previous = null
        }
        break
    }
  }
  if (next.pendingSave && Object.keys(next.values).length === 0) next.pendingSave = false
  if (!chips.length) chips.push({ kind: 'none', label: say('समझ नहीं आया', 'Not understood') })
  if (warned) effects.push({ type: 'chime', kind: 'warn' })
  else if (wrote) effects.push({ type: 'chime', kind: 'ok' })
  next.log = [...f.log, { id: seq++, heard: r.transcript, engine: r.engine === 'rules' ? engine : `${engine} · ${r.engine}`, chips, reply: r.reply, at: new Date().toISOString() }].slice(-60)
  return { next, effects }
}

export function fieldGarmentLabel(meta: Meta | null, key: string, lang: Lang): string {
  const g = garmentOf(meta, key)
  return g ? (lang === 'hi' ? g.hi : g.en) : key
}

export function toOrder(f: Fitting): NewOrder {
  const sources = new Set(Object.values(f.values).map((e) => e.source))
  const source: NewOrder['source'] = sources.has('keypad') || sources.has('previous')
    ? (sources.has('voice') || sources.has('llm') ? 'mixed' : 'manual')
    : 'voice'
  const c = f.customer
  const customer = c?.id
    ? { id: c.id, ...(c.phone ? { phone: c.phone } : {}) }
    : { name: c?.name || c?.spoken || '', spoken: c?.spoken || c?.name || '', ...(c?.phone ? { phone: c.phone } : {}) }
  const notes = [...f.notes, ...(f.tags.length ? [`Tags: ${f.tags.join(', ')}`] : [])].join(' | ')
  return {
    customer,
    garment: f.garment,
    measurements: plainValues(f),
    delivery_date: f.delivery,
    price: f.price,
    advance: f.advance,
    notes: notes || null,
    transcript: f.log.filter((l) => l.heard).map((l) => ({ text: l.heard, at: l.at, engine: l.engine })),
    source,
  }
}

export function saveBlockers(f: Fitting, lang: Lang): string[] {
  const out: string[] = []
  if (!f.customer || !(f.customer.name || f.customer.spoken)) out.push(lang === 'hi' ? 'ग्राहक का नाम बोलिए' : 'Say the customer’s name')
  if (Object.keys(f.values).length === 0) out.push(lang === 'hi' ? 'कम से कम एक नाप चाहिए' : 'Take at least one measurement')
  if (f.price !== null && f.advance !== null && f.advance > f.price) out.push(lang === 'hi' ? 'एडवांस दाम से ज़्यादा है' : 'Advance is more than the price')
  return out
}
