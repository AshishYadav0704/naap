import type { Lang } from './types'

const VULGAR: Record<string, string> = { '0.125': '⅛', '0.25': '¼', '0.375': '⅜', '0.5': '½', '0.625': '⅝', '0.75': '¾', '0.875': '⅞' }

/** 14.5 -> "14½", 14.75 -> "14¾", 36 -> "36" */
export function inches(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return '—'
  const whole = Math.floor(v)
  const frac = Math.round((v - whole) * 1000) / 1000
  if (frac === 0) return String(whole)
  const glyph = VULGAR[String(frac)]
  return glyph ? `${whole || ''}${glyph}` : String(Math.round(v * 100) / 100)
}

export function rupees(v: number | null | undefined): string {
  if (v === null || v === undefined) return '—'
  return '₹' + Math.round(v).toLocaleString('en-IN')
}

const HI_MONTHS = ['जनवरी', 'फ़रवरी', 'मार्च', 'अप्रैल', 'मई', 'जून', 'जुलाई', 'अगस्त', 'सितंबर', 'अक्टूबर', 'नवंबर', 'दिसंबर']
const HI_DAYS = ['रविवार', 'सोमवार', 'मंगलवार', 'बुधवार', 'गुरुवार', 'शुक्रवार', 'शनिवार']

export function parseISODate(iso: string): Date {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function todayISO(): string {
  const now = new Date()
  const ist = new Date(now.getTime() + (now.getTimezoneOffset() + 330) * 60000)
  return `${ist.getFullYear()}-${String(ist.getMonth() + 1).padStart(2, '0')}-${String(ist.getDate()).padStart(2, '0')}`
}

export function daysFromToday(iso: string, today = todayISO()): number {
  return Math.round((parseISODate(iso).getTime() - parseISODate(today).getTime()) / 86400000)
}

export function dateLabel(iso: string | null | undefined, lang: Lang, withWeekday = true): string {
  if (!iso) return lang === 'hi' ? 'तय नहीं' : 'Not set'
  const d = parseISODate(iso)
  if (lang === 'hi') return `${d.getDate()} ${HI_MONTHS[d.getMonth()]}${withWeekday ? `, ${HI_DAYS[d.getDay()]}` : ''}`
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', ...(withWeekday ? { weekday: 'short' } : {}) })
}

export function relativeDue(iso: string | null, lang: Lang): string {
  if (!iso) return lang === 'hi' ? 'तारीख तय नहीं' : 'No date'
  const n = daysFromToday(iso)
  if (lang === 'hi') {
    if (n === 0) return 'आज'
    if (n === 1) return 'कल'
    if (n === 2) return 'परसों'
    if (n < 0) return `${-n} दिन लेट`
    return `${n} दिन में`
  }
  if (n === 0) return 'Today'
  if (n === 1) return 'Tomorrow'
  if (n < 0) return `${-n} day${n === -1 ? '' : 's'} late`
  return `In ${n} days`
}

export function shortDate(iso: string | null | undefined, lang: Lang): string {
  if (!iso) return ''
  return dateLabel(iso.slice(0, 10), lang, false)
}

export function phoneLabel(p?: string | null): string {
  if (!p) return ''
  return p.length === 10 ? `${p.slice(0, 5)} ${p.slice(5)}` : p
}

export function displayName(name?: string | null, spoken?: string | null, lang: Lang = 'hi'): string {
  if (lang === 'hi' && spoken && /[ऀ-ॿ]/.test(spoken)) return spoken
  return name || spoken || ''
}
