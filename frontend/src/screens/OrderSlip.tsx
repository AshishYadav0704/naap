import { ArrowLeft, Check, MessageCircle, Printer, Ruler } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Button, Note, STATUS_LABEL, STATUS_ORDER, StatusSteps, waLink } from '../components/ui'
import { fieldGarmentLabel, fieldLabel, garmentOf } from '../fitting/model'
import { api } from '../lib/api'
import { dateLabel, displayName, inches, phoneLabel, rupees, shortDate } from '../lib/format'
import { go } from '../lib/router'
import { useApp } from '../lib/settings'
import type { Order, Status } from '../lib/types'

export function OrderSlip({ id }: { id: number }) {
  const { settings, meta } = useApp()
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  const [o, setO] = useState<Order | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { api.order(id).then(setO).catch((e: Error) => setError(e.message)) }, [id])
  if (error) return <div className="mx-auto max-w-2xl px-4 pt-6"><Note tone="warn">{error}</Note></div>
  if (!o) return <div className="mx-auto max-w-2xl px-4 pt-6 text-muted">{t('लोड हो रहा है…', 'Loading…')}</div>

  const g = garmentOf(meta, o.garment)
  const values = o.measurements?.values ?? {}
  const keys = [...(g?.fields.map((f) => f.key) ?? []), ...Object.keys(values).filter((k) => !g?.fields.some((f) => f.key === k))].filter((k) => values[k] !== undefined)
  const balance = o.price !== null ? o.price - (o.advance ?? 0) : null
  const name = displayName(o.customer_name, o.customer_spoken, 'hi')
  const fresh = Date.now() - new Date(o.created_at).getTime() < 5 * 60 * 1000
  const message = [
    `नमस्ते ${name} जी,`,
    `आपका ${fieldGarmentLabel(meta, o.garment, 'hi')} का ऑर्डर ${o.code} दर्ज हो गया है।`,
    o.delivery_date ? `डिलीवरी: ${dateLabel(o.delivery_date, 'hi')}` : '',
    o.price !== null ? `कुल ₹${o.price}${o.advance ? `, एडवांस ₹${o.advance}` : ''}${balance ? `, बाकी ₹${balance}` : ''}` : '',
    `— ${settings.shopName}`,
  ].filter(Boolean).join('\n')
  const setStatus = async (s: Status) => {
    try { setO(await api.updateOrder(o.id, { status: s })) } catch (e) { setError((e as Error).message) }
  }
  const next = STATUS_ORDER[STATUS_ORDER.indexOf(o.status) + 1] as Status | undefined

  return (
    <div className="mx-auto max-w-2xl px-4 pb-28 pt-4">
      <div className="no-print mb-3 flex flex-wrap items-center justify-between gap-2">
        <button type="button" onClick={() => go('/today')} className="inline-flex items-center gap-1.5 text-[15px] font-semibold text-muted hover:text-ink">
          <ArrowLeft size={17} />{t('आज का काम', 'Today')}
        </button>
        {fresh ? <span className="inline-flex items-center gap-1.5 rounded-full bg-thread-soft px-3 py-1 text-[15px] font-semibold text-thread"><Check size={16} />{t('ऑर्डर सेव हो गया', 'Order saved')}</span> : null}
      </div>

      <article className="print-sheet rounded-[var(--radius-card)] border border-rule bg-card">
        <header className="flex items-start justify-between gap-4 border-b border-dashed border-rule px-6 py-5">
          <div>
            <p className="text-[15px] text-muted">{settings.shopName}</p>
            <h1 className="text-[28px] font-extrabold leading-tight">{name}</h1>
            <p className="text-[15px] text-muted">{o.customer_name}{o.customer_phone ? ` · ${phoneLabel(o.customer_phone)}` : ''}</p>
          </div>
          <div className="text-right">
            <p className="num text-[22px] font-extrabold">{o.code}</p>
            <p className="text-[15px] text-muted">{shortDate(o.created_at, lang)}</p>
          </div>
        </header>
        <div className="grid grid-cols-2 gap-4 border-b border-dashed border-rule px-6 py-4 text-[16px] sm:grid-cols-4">
          <div><p className="text-[13px] text-faint">{t('कपड़ा', 'Garment')}</p><p className="font-bold">{fieldGarmentLabel(meta, o.garment, lang)}</p></div>
          <div><p className="text-[13px] text-faint">{t('डिलीवरी', 'Delivery')}</p><p className="font-bold">{dateLabel(o.delivery_date, lang)}</p></div>
          <div><p className="text-[13px] text-faint">{t('दाम', 'Price')}</p><p className="num font-bold">{rupees(o.price)}</p></div>
          <div><p className="text-[13px] text-faint">{t('बाकी', 'Balance')}</p><p className="num font-bold">{balance !== null ? rupees(balance) : '—'}</p></div>
        </div>
        <dl className="grid grid-cols-2 gap-x-8 px-6 py-3">
          {keys.map((k) => (
            <div key={k} className="flex items-baseline justify-between border-b border-rule-soft py-2">
              <dt className="text-[16px]">{fieldLabel(meta, k, 'hi')} <span className="text-[13px] text-faint">{fieldLabel(meta, k, 'en')}</span></dt>
              <dd className="num text-[22px] font-semibold text-inkblue">{inches(values[k])}</dd>
            </div>
          ))}
        </dl>
        {o.notes ? <p className="px-6 pb-3 text-[16px]"><span className="text-muted">{t('नोट', 'Notes')}:</span> {o.notes}</p> : null}
        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-dashed border-rule px-6 py-4">
          <StatusSteps status={o.status} lang={lang} />
          <p className="text-[13px] text-faint">{o.measurements?.source === 'voice' ? t('नाप बोलकर लिया गया', 'Measured by voice') : o.measurements?.source === 'mixed' ? t('बोलकर और हाथ से', 'Voice and keypad') : t('हाथ से लिखा', 'Entered by hand')}</p>
        </footer>
      </article>

      <div className="no-print mt-4 flex flex-wrap gap-2">
        <a href={waLink(o.customer_phone, message)} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-2 rounded-full bg-thread px-4 font-semibold text-white hover:opacity-90">
          <MessageCircle size={18} />{t('ग्राहक को WhatsApp करें', 'WhatsApp the customer')}
        </a>
        <Button onClick={() => window.print()}><Printer size={18} />{t('पर्ची छापें', 'Print slip')}</Button>
        {next ? <Button onClick={() => void setStatus(next)}>{t('अगला: ', 'Next: ')}{STATUS_LABEL[next][lang]}</Button> : null}
        <Button variant="tape" onClick={() => go('/measure')}><Ruler size={18} />{t('अगला ग्राहक', 'Next customer')}</Button>
      </div>
      {o.measurements?.transcript?.length && o.measurements.transcript[0].engine !== 'seed' ? (
        <details className="no-print mt-5 rounded-[var(--radius-card)] border border-rule bg-card px-5 py-3">
          <summary className="cursor-pointer text-[16px] font-semibold">{t('जो बोला गया था (हर नंबर कहाँ से आया)', 'What was said (where each number came from)')}</summary>
          <ol className="mt-2 space-y-1 text-[15px]">
            {o.measurements.transcript.map((l, i) => <li key={i}>“{l.text}” <span className="text-[12px] text-faint">{l.engine}</span></li>)}
          </ol>
        </details>
      ) : null}
    </div>
  )
}
