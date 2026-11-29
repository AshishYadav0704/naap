import { MessageCircle, Mic, Ruler, Send } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Button, Note, STATUS_LABEL, STATUS_ORDER, StatusSteps, waLink } from '../components/ui'
import { MicButton } from '../components/VoiceControls'
import { fieldGarmentLabel } from '../fitting/model'
import { api } from '../lib/api'
import { dateLabel, daysFromToday, displayName, relativeDue, rupees, todayISO } from '../lib/format'
import { go } from '../lib/router'
import { useApp } from '../lib/settings'
import type { Order, Status, Summary } from '../lib/types'
import { speak } from '../voice/speaker'
import { useVoice } from '../voice/useVoice'

export function Today() {
  const { settings, meta } = useApp()
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  const [orders, setOrders] = useState<Order[] | null>(null)
  const [summary, setSummary] = useState<Summary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [answer, setAnswer] = useState<string>('')
  const [highlight, setHighlight] = useState<number[]>([])
  const [question, setQuestion] = useState('')
  const [showDelivered, setShowDelivered] = useState(false)

  const load = useCallback(async () => {
    try {
      const [o, s] = await Promise.all([api.orders(), api.summary()])
      setOrders(o)
      setSummary(s)
      setError(null)
    } catch (err) {
      setError((err as Error).message)
    }
  }, [])
  useEffect(() => { void load() }, [load])

  const serverTts = meta?.providers.tts.id === 'sarvam-tts'
  const serverStt = !!meta && meta.providers.stt.id !== 'browser-stt'
  const ask = useCallback(async (text: string) => {
    setQuestion(text)
    try {
      const r = await api.ask(text, lang)
      setAnswer(r.reply)
      setHighlight(r.order_ids ?? [])
      if (r.intent === 'open_customer' && r.customer_id) {
        void speak(r.reply, lang === 'hi' ? 'hi-IN' : 'en-IN', serverTts)
        go(`/customers/${r.customer_id}`)
        return
      }
      if (r.intent === 'new_measurement') {
        go('/measure')
        return
      }
      void speak(r.reply, lang === 'hi' ? 'hi-IN' : 'en-IN', serverTts)
    } catch (err) {
      setAnswer((err as Error).message)
    }
  }, [lang, serverTts])

  const voice = useVoice({ lang: lang === 'hi' ? 'hi-IN' : 'en-IN', serverStt, onFinal: (text) => void ask(text), continuous: false, idleTimeoutMs: 15000 })

  const advance = async (o: Order) => {
    const next = STATUS_ORDER[STATUS_ORDER.indexOf(o.status) + 1] as Status | undefined
    if (!next) return
    try {
      await api.updateOrder(o.id, { status: next })
      await load()
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const groups = useMemo(() => {
    const today = todayISO()
    const open = (orders ?? []).filter((o) => o.status !== 'delivered')
    const by = (fn: (o: Order) => boolean) => open.filter(fn)
    return [
      { key: 'late', title: t('लेट', 'Late'), tone: 'red', items: by((o) => !!o.delivery_date && o.delivery_date < today) },
      { key: 'today', title: t('आज देना है', 'Due today'), tone: 'tape', items: by((o) => o.delivery_date === today) },
      { key: 'tomorrow', title: t('कल', 'Tomorrow'), tone: '', items: by((o) => !!o.delivery_date && daysFromToday(o.delivery_date) === 1) },
      { key: 'week', title: t('इस हफ़्ते', 'This week'), tone: '', items: by((o) => !!o.delivery_date && daysFromToday(o.delivery_date) >= 2 && daysFromToday(o.delivery_date) <= 7) },
      { key: 'later', title: t('बाद में', 'Later'), tone: '', items: by((o) => !o.delivery_date || daysFromToday(o.delivery_date) > 7) },
    ].filter((g) => g.items.length)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [orders, lang])
  const delivered = (orders ?? []).filter((o) => o.status === 'delivered')

  const nextLabel = (s: Status) => {
    const n = STATUS_ORDER[STATUS_ORDER.indexOf(s) + 1] as Status | undefined
    return n ? STATUS_LABEL[n][lang] : null
  }
  const readyMessage = (o: Order) => {
    const garment = fieldGarmentLabel(meta, o.garment, 'hi')
    const balance = o.price !== null ? o.price - (o.advance ?? 0) : null
    return `नमस्ते ${o.customer_spoken || o.customer_name} जी, आपका ${garment} (ऑर्डर ${o.code}) तैयार है।${balance ? ` बाकी: ₹${balance}।` : ''} — ${settings.shopName}`
  }

  return (
    <div className="mx-auto max-w-6xl px-4 pb-28 pt-6 lg:pb-12">
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_400px]">
        <div className="min-w-0">
          <p className="text-[16px] text-muted">{dateLabel(todayISO(), lang)}</p>
          <h1 className="mt-1 text-[32px] font-extrabold leading-tight sm:text-[40px]">
            {summary
              ? lang === 'hi'
                ? `आज ${summary.due_today} डिलीवरी, ${summary.overdue} लेट`
                : `${summary.due_today} due today, ${summary.overdue} late`
              : t('आज का काम', 'Today’s work')}
          </h1>
          {summary ? (
            <p className="mt-1 text-[17px] text-muted">
              {t(`${summary.open} ऑर्डर चल रहे हैं, ${summary.customers} ग्राहक`, `${summary.open} orders in progress, ${summary.customers} customers`)}
            </p>
          ) : null}
          <button
            type="button"
            onClick={() => go('/measure')}
            className="mt-5 flex w-full items-center gap-4 rounded-[var(--radius-card)] bg-tape px-5 py-4 text-left hover:bg-tape-deep sm:w-auto sm:pr-8"
          >
            <span className="flex h-12 w-12 items-center justify-center rounded-full bg-ink text-tape"><Ruler size={24} /></span>
            <span>
              <span className="block text-[20px] font-extrabold">{t('नया नाप लें', 'Start a fitting')}</span>
              <span className="block text-[15px] text-ink/70">{t('एक बार टैप करें, फिर बस बोलते जाइए', 'Tap once, then just keep talking')}</span>
            </span>
          </button>

          {error ? <div className="mt-4"><Note tone="warn">{error}</Note></div> : null}

          <div className="mt-8 space-y-7">
            {orders === null && !error ? <p className="text-muted">{t('लोड हो रहा है…', 'Loading…')}</p> : null}
            {orders && !groups.length ? (
              <Note>{t('कोई ऑर्डर बाकी नहीं। नया नाप लेकर शुरू करें।', 'No open orders. Start a fitting to add one.')}</Note>
            ) : null}
            {groups.map((g) => (
              <section key={g.key} aria-labelledby={`grp-${g.key}`}>
                <h2 id={`grp-${g.key}`} className={`mb-2 flex items-baseline gap-2 text-[19px] font-bold ${g.tone === 'red' ? 'text-redpen' : ''}`}>
                  {g.title}<span className="num text-[15px] font-medium text-faint">{g.items.length}</span>
                </h2>
                <ul className="divide-y divide-rule-soft overflow-hidden rounded-[var(--radius-card)] border border-rule bg-card">
                  {g.items.map((o) => {
                    const balance = o.price !== null ? o.price - (o.advance ?? 0) : null
                    return (
                      <li key={o.id} className={`flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 ${highlight.includes(o.id) ? 'bg-tape-soft' : ''}`}>
                        <button type="button" onClick={() => go(`/order/${o.id}`)} className="min-w-0 flex-1 text-left">
                          <p className="truncate text-[18px] font-bold">{displayName(o.customer_name, o.customer_spoken, lang)}</p>
                          <p className="text-[15px] text-muted">
                            {fieldGarmentLabel(meta, o.garment, lang)} · <span className={g.tone === 'red' ? 'font-semibold text-redpen' : ''}>{relativeDue(o.delivery_date, lang)}</span>
                            {balance ? ` · ${t('बाकी', 'due')} ${rupees(balance)}` : ''}
                          </p>
                        </button>
                        <StatusSteps status={o.status} lang={lang} />
                        <div className="flex gap-2">
                          {o.status === 'ready' ? (
                            <a className="inline-flex min-h-10 items-center gap-1.5 rounded-full border border-thread/40 px-3 text-[15px] font-semibold text-thread hover:bg-thread-soft"
                              href={waLink(o.customer_phone, readyMessage(o))} target="_blank" rel="noreferrer">
                              <MessageCircle size={17} />{t('बताएँ', 'Notify')}
                            </a>
                          ) : null}
                          {nextLabel(o.status) ? (
                            <Button className="min-h-10 px-3 text-[15px]" onClick={() => void advance(o)}>
                              {nextLabel(o.status)}
                            </Button>
                          ) : null}
                        </div>
                      </li>
                    )
                  })}
                </ul>
              </section>
            ))}
            {delivered.length ? (
              <section>
                <button type="button" className="text-[16px] font-semibold text-muted underline-offset-4 hover:underline" onClick={() => setShowDelivered((v) => !v)}>
                  {showDelivered ? t('दिए गए ऑर्डर छिपाएँ', 'Hide delivered') : t(`दिए गए ऑर्डर (${delivered.length})`, `Delivered (${delivered.length})`)}
                </button>
                {showDelivered ? (
                  <ul className="mt-2 divide-y divide-rule-soft rounded-[var(--radius-card)] border border-rule bg-card">
                    {delivered.map((o) => (
                      <li key={o.id}>
                        <button type="button" onClick={() => go(`/order/${o.id}`)} className="flex w-full items-center justify-between px-4 py-3 text-left">
                          <span className="font-semibold">{displayName(o.customer_name, o.customer_spoken, lang)} <span className="font-normal text-muted">· {fieldGarmentLabel(meta, o.garment, lang)}</span></span>
                          <span className="text-[15px] text-faint">{o.code}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                ) : null}
              </section>
            ) : null}
          </div>
        </div>

        <aside className="lg:pt-14">
          <section aria-labelledby="ask-title" className="rounded-[var(--radius-card)] border border-rule bg-card p-5 lg:sticky lg:top-20">
            <h2 id="ask-title" className="text-[19px] font-bold">{t('बोलकर पूछिए', 'Ask by voice')}</h2>
            <p className="text-[15px] text-muted">{t('दुकान का हिसाब, बिना रजिस्टर पलटे।', 'Your shop’s work, without turning register pages.')}</p>
            <div className="mt-4 flex items-center gap-4">
              <MicButton
                state={voice.state}
                size="md"
                onClick={() => (voice.listening ? voice.stop('idle') : void voice.start())}
                labels={{ idle: t('पूछिए', 'Ask'), starting: t('माइक खुल रहा है', 'Opening mic'), listening: t('सुन रहा हूँ', 'Listening'), speaking: t('बोल रहा हूँ', 'Speaking'), paused: t('पूछिए', 'Ask'), blocked: t('माइक उपलब्ध नहीं', 'Mic unavailable') }}
              />
              <p className="min-h-12 flex-1 text-[17px]" aria-live="polite">
                {voice.interim ? <span className="italic text-ink/70">“{voice.interim}”</span>
                  : answer ? <span className="font-semibold text-inkblue">{answer}</span>
                    : <span className="text-faint">{t('जैसे: “आज किसकी डिलीवरी है?”', 'e.g. “What’s due today?”')}</span>}
              </p>
            </div>
            {question && !voice.interim ? <p className="mt-2 text-[14px] text-faint">{t('सवाल', 'You asked')}: “{question}”</p> : null}
            {voice.error ? <div className="mt-3"><Note tone="warn">{voice.error}</Note></div> : null}
            <div className="mt-4 flex flex-wrap gap-2">
              {[t('आज किसकी डिलीवरी है?', 'What is due today?'), t('कौन से ऑर्डर लेट हैं?', 'Which orders are late?'), t('सुनीता का नाप', 'Sunita’s measurements')].map((q) => (
                <button key={q} type="button" onClick={() => void ask(q)} className="rounded-full border border-rule px-3 py-1.5 text-[15px] hover:border-ink/40">
                  {q}
                </button>
              ))}
            </div>
            <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); const q = (e.currentTarget.elements.namedItem('q') as HTMLInputElement); if (q.value.trim()) { void ask(q.value.trim()); q.value = '' } }}>
              <input name="q" aria-label={t('सवाल लिखें', 'Type a question')} placeholder={t('या लिखकर पूछें', 'Or type a question')} className="min-h-11 flex-1 rounded-full border border-rule bg-paper px-4 outline-none focus:border-inkblue" />
              <Button type="submit" aria-label={t('सवाल भेजें', 'Send question')}><Send size={18} /></Button>
            </form>
            <p className="mt-4 flex items-center gap-2 text-[13px] text-faint"><Mic size={14} />{t('माइक सिर्फ़ टैप करने पर खुलता है।', 'The mic opens only when you tap it.')}</p>
          </section>
        </aside>
      </div>
    </div>
  )
}
