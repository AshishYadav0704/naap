import { CalendarDays, Check, ChevronDown, IndianRupee, Keyboard, ListRestart, Pencil, RotateCcw, Send, StickyNote, Undo2, UserRound } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Keypad } from '../components/Keypad'
import { TapeReader } from '../components/TapeReader'
import { Button, Note, Sheet } from '../components/ui'
import { MicButton, Waveform } from '../components/VoiceControls'
import {
  applyParse, emptyFitting, expectedField, fieldGarmentLabel, fieldLabel, garmentOf, localFlags, orderedFields,
  plainValues, saveBlockers, toOrder, type Effect, type Fitting,
} from '../fitting/model'
import { api } from '../lib/api'
import { dateLabel, inches, phoneLabel, rupees, shortDate } from '../lib/format'
import { go } from '../lib/router'
import { useApp } from '../lib/settings'
import type { ParseResponse } from '../lib/types'
import { chime, speak, stopSpeaking } from '../voice/speaker'
import { useVoice } from '../voice/useVoice'

interface Props { customerId?: number; reuse?: boolean; garment?: string }

export function Measure({ customerId, reuse, garment }: Props) {
  const { settings, meta } = useApp()
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  const [fitting, setFitting] = useState<Fitting>(() => emptyFitting(garment ?? 'blouse'))
  const fRef = useRef(fitting)
  const queue = useRef<Promise<void>>(Promise.resolve())
  const [busy, setBusy] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [typed, setTyped] = useState('')
  const [keypad, setKeypad] = useState<string | null>(null)
  const [lastReply, setLastReply] = useState('')
  const [showLog, setShowLog] = useState(false)

  const commit = useCallback((next: Fitting) => {
    fRef.current = next
    setFitting(next)
  }, [])

  const serverStt = meta?.providers.stt.id !== undefined && meta.providers.stt.id !== 'browser-stt'
  const serverTts = meta?.providers.tts.id === 'sarvam-tts'
  const voiceLang = lang === 'hi' ? 'hi-IN' : 'en-IN'

  const say = useCallback(async (text: string, latin?: string) => {
    setLastReply(text)
    await voice.whileSpeaking(() => speak(text, voiceLang, serverTts, latin))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [voiceLang, serverTts])

  /* ---------------------------------------------------- load a known customer */
  useEffect(() => {
    if (!customerId) return
    let cancelled = false
    ;(async () => {
      try {
        const c = await api.customer(customerId)
        const g = garment ?? c.measurements[0]?.garment ?? 'blouse'
        const latest = await api.latest(customerId, g)
        if (cancelled) return
        const prev = latest.taken_at ? { garment: g, values: latest.values, taken_at: latest.taken_at } : null
        const base = emptyFitting(g)
        base.customer = { id: c.id, name: c.name, spoken: c.name_spoken, phone: c.phone }
        base.previous = prev
        if (reuse && prev) {
          base.values = Object.fromEntries(Object.entries(prev.values).map(([k, v]) => [k, { value: v, source: 'previous' as const, flags: [] }]))
        }
        commit(base)
      } catch (err) {
        setError((err as Error).message)
      }
    })()
    return () => { cancelled = true }
  }, [customerId, reuse, garment, commit])

  /* ------------------------------------------------------------- save order */
  const doSave = useCallback(async () => {
    const f = fRef.current
    const blockers = saveBlockers(f, lang)
    if (blockers.length) {
      commit({ ...f, pendingSave: false })
      chime('warn')
      await say(blockers[0])
      return
    }
    setSaving(true)
    try {
      const order = await api.createOrder(toOrder(f))
      if (settings.chime) chime('saved')
      voice.stop('idle')
      const due = order.delivery_date ? t(`, डिलीवरी ${dateLabel(order.delivery_date, 'hi')}`, `, delivery ${dateLabel(order.delivery_date, 'en')}`) : ''
      void speak(t(`सेव हो गया। ऑर्डर ${order.code}${due}`, `Saved. Order ${order.code}${due}`), voiceLang, serverTts)
      go(`/order/${order.id}`)
    } catch (err) {
      setError((err as Error).message)
      commit({ ...fRef.current, pendingSave: false })
    } finally {
      setSaving(false)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang, settings.chime, voiceLang, serverTts, say, commit])

  /* ------------------------------------------------ understand one utterance */
  const process = useCallback(async (text: string, engine: string) => {
    const f = fRef.current
    setBusy(true)
    setError(null)
    let r: ParseResponse
    try {
      r = await api.parse(text, {
        garment: f.garment, values: plainValues(f), last_field: f.lastField, awaiting: f.awaiting,
        pending_save: f.pendingSave, customer_id: f.customer?.id ?? null, expected: expectedField(f, meta), language: lang,
      })
    } catch (err) {
      setError((err as Error).message)
      setBusy(false)
      return
    }
    const { next, effects } = applyParse(fRef.current, r, engine, meta, lang)
    commit(next)
    setBusy(false)
    await runEffects(effects, r, next)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [meta, lang, commit])

  const runEffects = async (effects: Effect[], r: ParseResponse, next: Fitting) => {
    const warned = effects.some((e) => e.type === 'chime' && e.kind === 'warn')
    for (const e of effects) {
      if (e.type === 'chime' && settings.chime) chime(e.kind)
      if (e.type === 'pause') voice.stop('paused')
    }
    if (effects.some((e) => e.type === 'save')) {
      await doSave()
      return
    }
    let text = ''
    if (next.pendingSave && !fRef.current.log.at(-2)?.chips.some((c) => c.label.includes('?'))) {
      const n = Object.keys(next.values).length
      text = t(`${n} नाप। ऑर्डर सेव करूँ? हाँ बोलिए`, `${n} measurements. Save the order? Say yes`)
    } else if (r.actions.some((a) => a.type === 'readback')) {
      text = r.reply
    } else {
      const spokenEffect = effects.find((e) => e.type === 'speak')
      if (spokenEffect && spokenEffect.type === 'speak') text = spokenEffect.text
      else if (settings.readBack || warned || r.actions.length === 0) text = r.reply
    }
    if (text) await say(text, (r as ParseResponse & { reply_latin?: string }).reply_latin)
  }

  const handleText = useCallback((text: string, engine: string) => {
    queue.current = queue.current.then(() => process(text, engine)).catch(() => undefined)
  }, [process])

  const voice = useVoice({ lang: voiceLang, serverStt, onFinal: handleText, continuous: true, idleTimeoutMs: 150000 })

  useEffect(() => () => stopSpeaking(), [])

  /* ----------------------------------------------------------- manual edits */
  const setManual = (field: string, value: number) => {
    const f = fRef.current
    const flags = localFlags(meta, f.garment, field, value, f.previous)
    const next: Fitting = {
      ...f,
      values: { ...f.values, [field]: { value, source: 'keypad', flags, confirmed: true } },
      undo: [...f.undo, { field, prev: f.values[field] ?? null }],
      lastField: field,
      lastRead: { field, value, seq: Date.now() },
      awaiting: f.awaiting === field ? null : f.awaiting,
      focus: f.focus === field ? null : f.focus,
    }
    commit(next)
    if (settings.chime) chime(flags.length ? 'warn' : 'ok')
  }
  const clearField = (field: string) => {
    const f = fRef.current
    const values = { ...f.values }
    delete values[field]
    commit({ ...f, values, focus: field, awaiting: f.awaiting === field ? null : f.awaiting })
  }
  const undoLast = () => handleText(t('पिछला हटाओ', 'undo'), 'button')
  const switchGarment = async (g: string) => {
    const f = fRef.current
    let previous = null
    if (f.customer?.id) {
      try {
        const latest = await api.latest(f.customer.id, g)
        previous = latest.taken_at ? { garment: g, values: latest.values, taken_at: latest.taken_at } : null
      } catch { /* keep going without history */ }
    }
    commit({ ...fRef.current, garment: g, previous, focus: null, skipped: [] })
  }
  const pickCandidate = async (id: number) => {
    try {
      const c = await api.customer(id)
      const latest = await api.latest(id, fRef.current.garment)
      commit({
        ...fRef.current,
        customer: { id: c.id, name: c.name, spoken: c.name_spoken, phone: c.phone },
        candidates: [],
        previous: latest.taken_at ? { garment: fRef.current.garment, values: latest.values, taken_at: latest.taken_at } : null,
      })
    } catch (err) {
      setError((err as Error).message)
    }
  }
  const reuseAll = () => {
    const f = fRef.current
    if (!f.previous) return
    const values = { ...f.values }
    for (const [k, v] of Object.entries(f.previous.values)) if (!values[k]) values[k] = { value: v, source: 'previous', flags: [] }
    commit({ ...f, values })
  }

  /* ------------------------------------------------------------------ view */
  const g = garmentOf(meta, fitting.garment)
  const fields = orderedFields(fitting, meta)
  const expected = expectedField(fitting, meta)
  const taken = fields.filter((k) => fitting.values[k]).length
  const read = fitting.lastRead
  const readEntry = read ? fitting.values[read.field] : undefined
  const micLabels = {
    idle: t('सुनना शुरू करें', 'Start listening'),
    starting: t('माइक खुल रहा है', 'Opening mic'),
    listening: t('सुन रहा हूँ — रोकने के लिए टैप करें', 'Listening — tap to pause'),
    speaking: t('बोल रहा हूँ', 'Speaking'),
    paused: t('रुका हुआ — फिर शुरू करें', 'Paused — tap to resume'),
    blocked: t('माइक उपलब्ध नहीं', 'Mic unavailable'),
  }
  const onMic = () => (voice.listening ? voice.stop('paused') : void voice.start())
  const blockers = saveBlockers(fitting, lang)
  const customerName = fitting.customer ? (lang === 'hi' && fitting.customer.spoken ? fitting.customer.spoken : fitting.customer.name) : null
  const balance = fitting.price !== null ? fitting.price - (fitting.advance ?? 0) : null

  const voicePanel = (compact: boolean) => (
    <div className={compact ? '' : 'rounded-[var(--radius-card)] border border-rule bg-card p-5'}>
      <div className="flex items-center gap-4">
        <MicButton state={voice.state} onClick={onMic} labels={micLabels} size={compact ? 'md' : 'lg'} />
        <div className="min-w-0 flex-1">
          <p className="text-[15px] font-semibold">
            {voice.state === 'listening' ? t('सुन रहा हूँ', 'Listening')
              : voice.state === 'speaking' ? t('जवाब दे रहा हूँ', 'Replying')
                : voice.state === 'paused' ? t('रुका हुआ', 'Paused')
                  : voice.state === 'starting' ? t('माइक खुल रहा है…', 'Opening microphone…')
                    : t('हाथ टेप पर, नाप बोलिए', 'Hands on the tape, speak the numbers')}
            {busy ? <span className="ml-2 text-faint">· {t('समझ रहा हूँ', 'understanding')}</span> : null}
          </p>
          <Waveform getAnalyser={voice.getAnalyser} active={voice.state === 'listening'} />
        </div>
      </div>
      <p className="mt-2 min-h-7 text-[17px] text-ink/80" aria-live="polite">
        {voice.interim ? <span className="italic">“{voice.interim}”</span>
          : lastReply ? <span className="text-inkblue">{lastReply}</span>
            : <span className="text-faint">{t('जैसे: “लंबाई साढ़े चौदह, छाती छत्तीस”', 'e.g. “length fourteen and a half, chest 36”')}</span>}
      </p>
      {voice.error ? <div className="mt-2"><Note tone="warn">{voice.error}</Note></div> : null}
      {!compact ? (
        <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); if (typed.trim()) { handleText(typed.trim(), 'typed'); setTyped('') } }}>
          <label className="sr-only" htmlFor="typed">{t('टाइप करें', 'Type instead')}</label>
          <input
            id="typed"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={t('या यहाँ लिखें: kamar 32', 'Or type: waist 32')}
            className="min-h-11 flex-1 rounded-full border border-rule bg-paper px-4 text-[16px] outline-none focus:border-inkblue"
          />
          <Button type="submit" variant="secondary" aria-label={t('भेजें', 'Send')}><Send size={18} /></Button>
        </form>
      ) : null}
    </div>
  )

  return (
    <div className="mx-auto max-w-6xl px-4 pb-44 pt-4 lg:pb-10">
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="min-w-0 space-y-4">
          {/* who and what */}
          <section className="rounded-[var(--radius-card)] border border-rule bg-card p-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-inkblue-soft text-inkblue"><UserRound size={22} /></span>
                <div className="min-w-0">
                  {customerName ? (
                    <>
                      <p className="truncate text-xl font-bold">{customerName}</p>
                      <p className="text-[14px] text-muted">
                        {fitting.customer?.id ? t('पुराने ग्राहक', 'Saved customer') : t('नया ग्राहक', 'New customer')}
                        {fitting.customer?.phone ? ` · ${phoneLabel(fitting.customer.phone)}` : ''}
                      </p>
                    </>
                  ) : (
                    <>
                      <p className="text-xl font-bold text-muted">{t('ग्राहक का नाम बोलिए', 'Say the customer’s name')}</p>
                      <p className="text-[14px] text-faint">{t('जैसे: “प्रिया जी का ब्लाउज”', 'e.g. “Priya ji ka blouse”')}</p>
                    </>
                  )}
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5" role="radiogroup" aria-label={t('कपड़ा', 'Garment')}>
                {meta?.garments.map((gm) => (
                  <button
                    key={gm.key}
                    type="button"
                    role="radio"
                    aria-checked={fitting.garment === gm.key}
                    onClick={() => void switchGarment(gm.key)}
                    className={`min-h-10 rounded-full px-3.5 text-[15px] font-semibold ${fitting.garment === gm.key ? 'bg-ink text-white' : 'border border-rule bg-card text-ink hover:border-ink/40'}`}
                  >
                    {lang === 'hi' ? gm.hi : gm.en}
                  </button>
                ))}
              </div>
            </div>
            {fitting.candidates.length ? (
              <div className="mt-3 flex flex-wrap items-center gap-2 text-[15px]">
                <span className="text-muted">{t('क्या यह हैं?', 'Did you mean')}</span>
                {fitting.candidates.map((c) => (
                  <Button key={c.id} variant="secondary" className="min-h-9 px-3 text-[15px]" onClick={() => void pickCandidate(c.id)}>
                    {lang === 'hi' && c.name_spoken ? c.name_spoken : c.name}{c.phone ? ` · ${c.phone.slice(-4)}` : ''}
                  </Button>
                ))}
              </div>
            ) : null}
            {fitting.previous ? (
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl bg-paper px-3 py-2 text-[15px]">
                <span className="text-muted">
                  {t(`पिछला ${fieldGarmentLabel(meta, fitting.previous.garment, 'hi')} नाप: ${shortDate(fitting.previous.taken_at, 'hi')}। हर नए नाप की तुलना इससे होगी।`,
                    `Last ${fieldGarmentLabel(meta, fitting.previous.garment, 'en').toLowerCase()} fitting: ${shortDate(fitting.previous.taken_at, 'en')}. New numbers are checked against it.`)}
                </span>
                <Button variant="ghost" className="min-h-9 px-3 text-[15px]" onClick={reuseAll}>
                  <ListRestart size={17} /> {t('वही नाप लें', 'Reuse all')}
                </Button>
              </div>
            ) : null}
          </section>

          <TapeReader
            value={read ? read.value : null}
            seq={read?.seq}
            label={read ? fieldLabel(meta, read.field, lang) : ''}
            sublabel={read ? fieldLabel(meta, read.field, lang === 'hi' ? 'en' : 'hi') : undefined}
            flagged={!!readEntry?.flags.some((x) => x.severity === 'warn') && !readEntry?.confirmed}
            nextLabel={expected ? fieldLabel(meta, expected, lang) : null}
            nextText={fitting.awaiting ? t('जाँचें', 'Check') : t('अगला नाप', 'Next')}
            emptyText={t('माइक चालू करें और पहला नाप बोलिए', 'Turn on the mic and say the first measurement')}
          />

          {error ? <Note tone="warn">{error}</Note> : null}

          {/* the register */}
          <section aria-labelledby="register-title" className="rounded-[var(--radius-card)] border border-rule bg-card">
            <div className="flex items-baseline justify-between border-b border-rule px-5 py-3">
              <h2 id="register-title" className="text-lg font-bold">{g ? (lang === 'hi' ? `${g.hi} का नाप` : `${g.en} measurements`) : ''}</h2>
              <p className="num text-[15px] text-muted">{t(`${taken} / ${fields.length} लिए`, `${taken} of ${fields.length} taken`)}</p>
            </div>
            <ol className="divide-y divide-rule-soft">
              {fields.map((key, i) => {
                const e = fitting.values[key]
                const warn = e?.flags.find((x) => x.severity === 'warn')
                const info = e?.flags.find((x) => x.severity === 'info')
                const isNext = key === expected && !e
                const isAwaiting = key === fitting.awaiting
                const prev = fitting.previous?.garment === fitting.garment ? fitting.previous.values[key] : undefined
                const fm = g?.fields.find((x) => x.key === key)
                return (
                  <li key={key} className={`relative flex items-center gap-3 px-5 py-3 ${isNext || isAwaiting ? 'bg-tape-soft/60' : ''}`}>
                    {isNext || isAwaiting ? <span className="absolute inset-y-0 left-0 w-1 bg-tape-deep" aria-hidden="true" /> : null}
                    <span className="num w-6 shrink-0 text-[14px] text-faint">{i + 1}</span>
                    <div className="min-w-0 flex-1">
                      <p className="text-[17px] font-semibold leading-tight">
                        {fieldLabel(meta, key, lang)}
                        <span className="ml-2 text-[14px] font-normal text-faint">{fieldLabel(meta, key, lang === 'hi' ? 'en' : 'hi')}</span>
                      </p>
                      {warn && !e?.confirmed ? (
                        <p className="text-[14px] font-medium text-redpen">
                          {warn.code === 'history' && warn.previous !== undefined
                            ? t(`पिछली बार ${inches(warn.previous)} था — “हाँ” या सही नाप बोलिए`, `Last time ${inches(warn.previous)} — say “yes” or the right number`)
                            : warn.suggestion !== undefined
                              ? t(`असामान्य — क्या ${inches(warn.suggestion)} है?`, `Unusual — did you mean ${inches(warn.suggestion)}?`)
                              : t(`असामान्य (आम तौर पर ${fm?.min}–${fm?.max})`, `Unusual (usually ${fm?.min}–${fm?.max})`)}
                        </p>
                      ) : e?.heard && e.source !== 'keypad' ? (
                        <p className="truncate text-[13px] text-faint">{e.source === 'previous' ? t('पिछले नाप से', 'From last fitting') : `“${e.heard}”${e.source === 'llm' ? ' · AI' : ''}`}</p>
                      ) : info ? (
                        <p className="text-[13px] text-faint">{info.message}</p>
                      ) : isNext ? (
                        <p className="text-[13px] font-semibold text-tape-deep">{t('अब यह बोलिए', 'Say this next')}</p>
                      ) : prev !== undefined ? (
                        <p className="text-[13px] text-faint">{t(`पिछली बार ${inches(prev)}`, `Last time ${inches(prev)}`)}</p>
                      ) : null}
                    </div>
                    <span className={`num min-w-16 text-right text-[30px] font-semibold leading-none ${e ? (warn && !e.confirmed ? 'text-redpen' : e.source === 'previous' ? 'text-inkblue/55' : 'text-inkblue') : 'text-rule'}`}>
                      {e ? inches(e.value) : '—'}
                    </span>
                    {warn && !e?.confirmed ? (
                      <Button variant="secondary" className="min-h-9 px-3 text-[14px]" onClick={() => handleText(t('हाँ', 'yes'), 'button')}>
                        <Check size={16} /> {t('सही', 'Keep')}
                      </Button>
                    ) : null}
                    <button
                      type="button"
                      onClick={() => setKeypad(key)}
                      className="rounded-full p-2 text-muted hover:bg-ink/5"
                      aria-label={t(`${fieldLabel(meta, key, 'hi')} लिखें`, `Edit ${fieldLabel(meta, key, 'en')}`)}
                    >
                      <Pencil size={18} />
                    </button>
                  </li>
                )
              })}
            </ol>
          </section>

          {/* order details */}
          <section aria-labelledby="order-title" className="rounded-[var(--radius-card)] border border-rule bg-card p-5">
            <h2 id="order-title" className="mb-3 text-lg font-bold">{t('ऑर्डर', 'Order')}</h2>
            <div className="grid gap-3 sm:grid-cols-3">
              <label className="block">
                <span className="mb-1 flex items-center gap-1.5 text-[14px] text-muted"><CalendarDays size={16} />{t('डिलीवरी', 'Delivery')}</span>
                <input type="date" value={fitting.delivery ?? ''} onChange={(e) => commit({ ...fRef.current, delivery: e.target.value || null })}
                  className="min-h-11 w-full rounded-xl border border-rule bg-paper px-3 outline-none focus:border-inkblue" />
                {fitting.delivery ? <span className="mt-1 block text-[13px] text-faint">{dateLabel(fitting.delivery, lang)}</span> : null}
              </label>
              <label className="block">
                <span className="mb-1 flex items-center gap-1.5 text-[14px] text-muted"><IndianRupee size={16} />{t('दाम', 'Price')}</span>
                <input inputMode="numeric" value={fitting.price ?? ''} onChange={(e) => commit({ ...fRef.current, price: e.target.value ? Math.max(0, Number(e.target.value.replace(/\D/g, ''))) : null })}
                  className="num min-h-11 w-full rounded-xl border border-rule bg-paper px-3 outline-none focus:border-inkblue" />
              </label>
              <label className="block">
                <span className="mb-1 flex items-center gap-1.5 text-[14px] text-muted"><IndianRupee size={16} />{t('एडवांस', 'Advance')}</span>
                <input inputMode="numeric" value={fitting.advance ?? ''} onChange={(e) => commit({ ...fRef.current, advance: e.target.value ? Math.max(0, Number(e.target.value.replace(/\D/g, ''))) : null })}
                  className="num min-h-11 w-full rounded-xl border border-rule bg-paper px-3 outline-none focus:border-inkblue" />
                {balance !== null ? <span className="mt-1 block text-[13px] text-faint">{t('बाकी', 'Balance')} {rupees(balance)}</span> : null}
              </label>
            </div>
            <div className="mt-3">
              <span className="mb-1 flex items-center gap-1.5 text-[14px] text-muted"><StickyNote size={16} />{t('डिज़ाइन नोट', 'Style notes')}</span>
              {fitting.notes.length || fitting.tags.length ? (
                <ul className="space-y-1 text-[16px]">
                  {fitting.notes.map((n, i) => <li key={i}>“{n}”</li>)}
                  {fitting.tags.length ? <li className="flex flex-wrap gap-1.5 pt-1">{fitting.tags.map((tg) => <span key={tg} className="rounded-full bg-inkblue-soft px-2.5 py-0.5 text-[14px] text-inkblue">{tg}</span>)}</li> : null}
                </ul>
              ) : (
                <p className="text-[15px] text-faint">{t('बोलिए: “नोट: गला गहरा, पीछे डोरी”', 'Say: “note: deep neck, back tie”')}</p>
              )}
            </div>
          </section>
        </div>

        {/* voice panel */}
        <aside className="hidden lg:block">
          <div className="sticky top-20 space-y-4">
            {voicePanel(false)}
            <div className="flex gap-2">
              <Button className="flex-1" onClick={() => handleText(t('पढ़ के सुनाओ', 'read back'), 'button')}><RotateCcw size={18} />{t('पढ़कर सुनाओ', 'Read back')}</Button>
              <Button className="flex-1" onClick={undoLast}><Undo2 size={18} />{t('पिछला हटाओ', 'Undo')}</Button>
            </div>
            <Button variant="primary" className="w-full min-h-13 text-[18px]" disabled={saving} onClick={() => commit({ ...fRef.current, pendingSave: true })}>
              {t('ऑर्डर सेव करें', 'Save order')}
            </Button>
            <TranscriptLog fitting={fitting} lang={lang} />
          </div>
        </aside>
      </div>

      {/* mobile dock */}
      <div className="fixed inset-x-0 bottom-[64px] z-30 border-t border-rule bg-card/95 px-4 py-3 backdrop-blur lg:hidden">
        {voicePanel(true)}
        <div className="mt-2 flex gap-2">
          <Button className="flex-1 min-h-10 text-[15px]" onClick={() => setShowLog(true)}><Keyboard size={17} />{t('लिखें / इतिहास', 'Type / history')}</Button>
          <Button variant="primary" className="flex-1 min-h-10 text-[15px]" disabled={saving} onClick={() => commit({ ...fRef.current, pendingSave: true })}>{t('सेव करें', 'Save')}</Button>
        </div>
      </div>

      <Sheet open={showLog} onClose={() => setShowLog(false)} title={t('लिखें और सुना हुआ', 'Type and history')}>
        <form className="mb-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); if (typed.trim()) { handleText(typed.trim(), 'typed'); setTyped('') } }}>
          <input value={typed} onChange={(e) => setTyped(e.target.value)} placeholder={t('जैसे: kamar 32', 'e.g. waist 32')} aria-label={t('टाइप करें', 'Type instead')}
            className="min-h-11 flex-1 rounded-full border border-rule bg-paper px-4 outline-none focus:border-inkblue" data-autofocus />
          <Button type="submit" variant="primary" aria-label={t('भेजें', 'Send')}><Send size={18} /></Button>
        </form>
        <div className="mb-3 flex gap-2">
          <Button className="flex-1" onClick={() => handleText(t('पढ़ के सुनाओ', 'read back'), 'button')}>{t('पढ़कर सुनाओ', 'Read back')}</Button>
          <Button className="flex-1" onClick={undoLast}>{t('पिछला हटाओ', 'Undo')}</Button>
        </div>
        <TranscriptLog fitting={fitting} lang={lang} />
      </Sheet>

      <Keypad
        open={keypad !== null}
        lang={lang}
        title={keypad ? `${fieldLabel(meta, keypad, lang)} · ${fieldLabel(meta, keypad, lang === 'hi' ? 'en' : 'hi')}` : ''}
        initial={keypad ? fitting.values[keypad]?.value : undefined}
        onClose={() => setKeypad(null)}
        onSave={(v) => { if (keypad) setManual(keypad, v); setKeypad(null) }}
        onClear={keypad && fitting.values[keypad] ? () => { clearField(keypad); setKeypad(null) } : undefined}
      />

      <Sheet
        open={fitting.pendingSave}
        onClose={() => commit({ ...fRef.current, pendingSave: false })}
        title={t('ऑर्डर सेव करें?', 'Save this order?')}
        footer={
          <>
            <Button variant="ghost" onClick={() => commit({ ...fRef.current, pendingSave: false })}>{t('नाप जारी रखें', 'Keep measuring')}</Button>
            <Button variant="primary" disabled={saving || blockers.length > 0} onClick={() => void doSave()} data-autofocus>
              {saving ? t('सेव हो रहा है…', 'Saving…') : t('हाँ, सेव करें', 'Yes, save order')}
            </Button>
          </>
        }
      >
        <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-[16px]">
          <dt className="text-muted">{t('ग्राहक', 'Customer')}</dt><dd className="font-semibold">{customerName ?? '—'}{fitting.customer?.isNew ? <span className="ml-2 text-[14px] font-normal text-faint">{t('(नया)', '(new)')}</span> : null}</dd>
          <dt className="text-muted">{t('कपड़ा', 'Garment')}</dt><dd className="font-semibold">{g ? (lang === 'hi' ? g.hi : g.en) : ''}</dd>
          <dt className="text-muted">{t('नाप', 'Measurements')}</dt><dd className="font-semibold">{taken} / {g?.fields.length ?? taken}</dd>
          <dt className="text-muted">{t('डिलीवरी', 'Delivery')}</dt><dd className="font-semibold">{dateLabel(fitting.delivery, lang)}</dd>
          <dt className="text-muted">{t('दाम / एडवांस', 'Price / advance')}</dt><dd className="font-semibold">{rupees(fitting.price)} / {rupees(fitting.advance)}</dd>
        </dl>
        {Object.values(fitting.values).some((e) => e.flags.some((x) => x.severity === 'warn') && !e.confirmed) ? (
          <div className="mt-3"><Note tone="warn">{t('कुछ नाप जाँचने बाकी हैं (लाल)। फिर भी सेव कर सकते हैं।', 'Some numbers are still flagged in red. You can still save.')}</Note></div>
        ) : null}
        {blockers.length ? <div className="mt-3"><Note tone="warn">{blockers.join('. ')}</Note></div> : (
          <p className="mt-4 flex items-center gap-2 text-[15px] text-muted"><ChevronDown size={16} className="-rotate-90" />{t('या बोलिए “हाँ”', 'Or just say “yes”')}</p>
        )}
      </Sheet>
    </div>
  )
}

function TranscriptLog({ fitting, lang }: { fitting: Fitting; lang: 'hi' | 'en' }) {
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  if (!fitting.log.length) {
    return <p className="text-[15px] text-faint">{t('जो सुना और जो लिखा, यहाँ दिखेगा।', 'What was heard, and what was written, appears here.')}</p>
  }
  return (
    <section aria-label={t('सुना हुआ', 'Heard')}>
      <h3 className="mb-2 text-[15px] font-bold text-muted">{t('सुना → लिखा', 'Heard → written')}</h3>
      <ol className="max-h-[340px] space-y-2 overflow-y-auto pr-1">
        {[...fitting.log].reverse().map((l) => (
          <li key={l.id} className="rounded-xl border border-rule-soft bg-paper px-3 py-2">
            <p className="text-[15px] text-ink/80">“{l.heard}”</p>
            <div className="mt-1 flex flex-wrap gap-1.5">
              {l.chips.map((c, i) => (
                <span key={i} className={`rounded-full px-2.5 py-0.5 text-[13px] font-semibold ${
                  c.kind === 'value' ? 'bg-inkblue-soft text-inkblue'
                    : c.kind === 'warn' ? 'bg-redpen-soft text-redpen'
                      : c.kind === 'none' ? 'bg-rule-soft text-faint'
                        : c.kind === 'customer' || c.kind === 'garment' ? 'bg-ink text-white'
                          : 'bg-tape-soft text-ink'}`}>{c.label}</span>
              ))}
            </div>
            <p className="mt-1 text-[12px] text-faint">{l.engine}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}
