import { ArrowLeft, ListRestart, MessageCircle, Phone, Ruler, Search } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Button, Note, StatusSteps, waLink } from '../components/ui'
import { MicButton } from '../components/VoiceControls'
import { fieldGarmentLabel, fieldLabel, garmentOf } from '../fitting/model'
import { api } from '../lib/api'
import { displayName, inches, phoneLabel, relativeDue, shortDate } from '../lib/format'
import { go } from '../lib/router'
import { useApp } from '../lib/settings'
import type { Customer, CustomerDetail, MeasurementSet } from '../lib/types'
import { useVoice } from '../voice/useVoice'

export function Customers({ id }: { id?: number }) {
  return id ? <CustomerPage id={id} /> : <CustomerList />
}

function CustomerList() {
  const { settings, meta } = useApp()
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  const [q, setQ] = useState('')
  const [list, setList] = useState<Customer[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    const id = window.setTimeout(() => {
      api.customers(q.trim() || undefined).then((r) => { setList(r); setError(null) }).catch((e: Error) => setError(e.message))
    }, 180)
    return () => window.clearTimeout(id)
  }, [q])
  const voice = useVoice({
    lang: lang === 'hi' ? 'hi-IN' : 'en-IN',
    serverStt: !!meta && meta.providers.stt.id !== 'browser-stt',
    onFinal: (text) => setQ(text.replace(/[।.?!]/g, '').replace(/\b(ka|ki|ke|naap|dikhao)\b|का|की|के|नाप|दिखाओ/g, '').trim()),
    continuous: false,
    idleTimeoutMs: 12000,
  })
  return (
    <div className="mx-auto max-w-3xl px-4 pb-28 pt-6">
      <h1 className="text-[32px] font-extrabold">{t('ग्राहक', 'Customers')}</h1>
      <p className="text-[16px] text-muted">{t('नाम बोलिए या लिखिए। हिंदी या अंग्रेज़ी, दोनों में मिल जाएगा।', 'Say or type a name, in Hindi or English script.')}</p>
      <div className="mt-4 flex items-center gap-3">
        <label className="relative flex-1">
          <span className="sr-only">{t('खोजें', 'Search')}</span>
          <Search size={18} className="absolute left-4 top-1/2 -translate-y-1/2 text-faint" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t('नाम या फ़ोन', 'Name or phone')}
            className="min-h-12 w-full rounded-full border border-rule bg-card pl-11 pr-4 text-[17px] outline-none focus:border-inkblue" />
        </label>
        <MicButton state={voice.state} size="md" onClick={() => (voice.listening ? voice.stop() : void voice.start())}
          labels={{ idle: t('नाम बोलिए', 'Say a name'), starting: '…', listening: t('सुन रहा हूँ', 'Listening'), speaking: '…', paused: t('नाम बोलिए', 'Say a name'), blocked: t('माइक उपलब्ध नहीं', 'Mic unavailable') }} />
      </div>
      {voice.interim ? <p className="mt-2 italic text-muted">“{voice.interim}”</p> : null}
      {voice.error ? <div className="mt-3"><Note tone="warn">{voice.error}</Note></div> : null}
      {error ? <div className="mt-3"><Note tone="warn">{error}</Note></div> : null}
      <ul className="mt-5 divide-y divide-rule-soft overflow-hidden rounded-[var(--radius-card)] border border-rule bg-card">
        {list?.map((c) => (
          <li key={c.id}>
            <button type="button" onClick={() => go(`/customers/${c.id}`)} className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left hover:bg-paper">
              <span className="min-w-0">
                <span className="block truncate text-[18px] font-bold">{displayName(c.name, c.name_spoken, lang)}</span>
                <span className="block text-[15px] text-muted">
                  {lang === 'hi' && c.name_spoken ? c.name : c.name_spoken}{c.phone ? ` · ${phoneLabel(c.phone)}` : ''}
                </span>
              </span>
              <span className="shrink-0 text-right text-[14px] text-faint">
                {c.last_measured ? t(`नाप ${shortDate(c.last_measured, 'hi')}`, `Measured ${shortDate(c.last_measured, 'en')}`) : ''}
                {c.order_count !== undefined ? <span className="block">{t(`${c.order_count} ऑर्डर`, `${c.order_count} orders`)}</span> : null}
              </span>
            </button>
          </li>
        ))}
        {list && !list.length ? <li className="px-4 py-6 text-center text-muted">{t('कोई ग्राहक नहीं मिला', 'No customer found')}</li> : null}
      </ul>
      {meta ? null : null}
    </div>
  )
}

function CustomerPage({ id }: { id: number }) {
  const { settings, meta } = useApp()
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  const [c, setC] = useState<CustomerDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    api.customer(id).then(setC).catch((e: Error) => setError(e.message))
  }, [id])
  const byGarment = useMemo(() => {
    const map = new Map<string, MeasurementSet[]>()
    for (const m of c?.measurements ?? []) map.set(m.garment, [...(map.get(m.garment) ?? []), m])
    return [...map.entries()]
  }, [c])
  if (error) return <div className="mx-auto max-w-3xl px-4 pt-6"><Note tone="warn">{error}</Note></div>
  if (!c) return <div className="mx-auto max-w-3xl px-4 pt-6 text-muted">{t('लोड हो रहा है…', 'Loading…')}</div>
  return (
    <div className="mx-auto max-w-3xl px-4 pb-28 pt-4">
      <button type="button" onClick={() => go('/customers')} className="mb-2 inline-flex items-center gap-1.5 text-[15px] font-semibold text-muted hover:text-ink">
        <ArrowLeft size={17} />{t('सभी ग्राहक', 'All customers')}
      </button>
      <h1 className="text-[32px] font-extrabold leading-tight">{displayName(c.name, c.name_spoken, lang)}</h1>
      <p className="text-[16px] text-muted">{lang === 'hi' && c.name_spoken ? c.name : c.name_spoken}{c.phone ? ` · ${phoneLabel(c.phone)}` : ''}</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button variant="tape" onClick={() => go(`/measure?customer=${c.id}`)}><Ruler size={18} />{t('नया नाप लें', 'New fitting')}</Button>
        {c.phone ? <a href={`tel:${c.phone}`} className="inline-flex min-h-11 items-center gap-2 rounded-full border border-rule bg-card px-4 font-semibold"><Phone size={17} />{t('कॉल', 'Call')}</a> : null}
        {c.phone ? <a href={waLink(c.phone, `नमस्ते ${c.name_spoken || c.name} जी — ${settings.shopName}`)} target="_blank" rel="noreferrer" className="inline-flex min-h-11 items-center gap-2 rounded-full border border-rule bg-card px-4 font-semibold"><MessageCircle size={17} />WhatsApp</a> : null}
      </div>

      <h2 className="mt-8 text-[22px] font-bold">{t('नाप का इतिहास', 'Measurement history')}</h2>
      <p className="text-[15px] text-muted">{t('हर फ़िटिंग अलग सेव होती है। पुराना नाप कभी मिटता नहीं।', 'Every fitting is saved separately. Old numbers are never overwritten.')}</p>
      {!byGarment.length ? <div className="mt-3"><Note>{t('अभी कोई नाप नहीं।', 'No measurements yet.')}</Note></div> : null}
      {byGarment.map(([garment, sets]) => {
        const g = garmentOf(meta, garment)
        const latest = sets[0]
        const before = sets[1]
        const keys = [...(g?.fields.map((f) => f.key) ?? []), ...Object.keys(latest.values).filter((k) => !g?.fields.some((f) => f.key === k))]
          .filter((k) => latest.values[k] !== undefined)
        return (
          <section key={garment} className="mt-4 rounded-[var(--radius-card)] border border-rule bg-card">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule px-5 py-3">
              <h3 className="text-[19px] font-bold">{fieldGarmentLabel(meta, garment, lang)}
                <span className="ml-2 text-[15px] font-normal text-muted">{shortDate(latest.taken_at, lang)} · {latest.source === 'voice' ? t('बोलकर', 'by voice') : latest.source === 'mixed' ? t('बोलकर + हाथ से', 'voice + keypad') : t('हाथ से', 'typed')}</span>
              </h3>
              <Button variant="ghost" className="min-h-9 px-3 text-[15px]" onClick={() => go(`/measure?customer=${c.id}&garment=${garment}&reuse=1`)}>
                <ListRestart size={17} />{t('यही नाप लेकर नया ऑर्डर', 'New order with these')}
              </Button>
            </div>
            <dl className="grid grid-cols-2 gap-x-6 sm:grid-cols-3">
              {keys.map((k) => {
                const v = latest.values[k]
                const old = before?.values[k]
                const diff = old !== undefined ? v - old : 0
                return (
                  <div key={k} className="flex items-baseline justify-between gap-2 border-b border-rule-soft px-5 py-2.5">
                    <dt className="text-[15px] text-muted">{fieldLabel(meta, k, lang)}</dt>
                    <dd className="num text-[20px] font-semibold text-inkblue">
                      {inches(v)}
                      {diff ? <span className={`ml-1 text-[13px] ${Math.abs(diff) >= 1.5 ? 'text-redpen' : 'text-faint'}`}>{diff > 0 ? '+' : '−'}{inches(Math.abs(diff))}</span> : null}
                    </dd>
                  </div>
                )
              })}
            </dl>
            {latest.transcript.length && latest.transcript[0].engine !== 'seed' ? (
              <details className="px-5 py-3">
                <summary className="cursor-pointer text-[15px] font-semibold text-muted">{t('जो बोला गया था', 'What was said')}</summary>
                <ul className="mt-2 space-y-1 text-[15px] text-ink/80">{latest.transcript.map((l, i) => <li key={i}>“{l.text}” <span className="text-[12px] text-faint">{l.engine}</span></li>)}</ul>
              </details>
            ) : null}
            {sets.length > 1 ? <p className="px-5 pb-3 pt-1 text-[14px] text-faint">{t(`इससे पहले ${sets.length - 1} बार नाप लिया गया`, `${sets.length - 1} earlier fitting(s) kept`)}</p> : null}
          </section>
        )
      })}

      <h2 className="mt-8 text-[22px] font-bold">{t('ऑर्डर', 'Orders')}</h2>
      <ul className="mt-2 divide-y divide-rule-soft rounded-[var(--radius-card)] border border-rule bg-card">
        {c.orders.map((o) => (
          <li key={o.id}>
            <button type="button" onClick={() => go(`/order/${o.id}`)} className="flex w-full flex-wrap items-center justify-between gap-2 px-4 py-3 text-left hover:bg-paper">
              <span><span className="font-bold">{fieldGarmentLabel(meta, o.garment, lang)}</span> <span className="text-muted">· {o.code} · {o.status === 'delivered' ? shortDate(o.delivery_date, lang) : relativeDue(o.delivery_date, lang)}</span></span>
              <StatusSteps status={o.status} lang={lang} />
            </button>
          </li>
        ))}
        {!c.orders.length ? <li className="px-4 py-4 text-muted">{t('अभी कोई ऑर्डर नहीं', 'No orders yet')}</li> : null}
      </ul>
    </div>
  )
}
