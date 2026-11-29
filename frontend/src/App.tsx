import { Home, Ruler, Settings as SettingsIcon, Users } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { Button, Note, Sheet } from './components/ui'
import { api } from './lib/api'
import { go, useRoute } from './lib/router'
import { AppContext, loadSettings, saveSettings, type Settings } from './lib/settings'
import type { Meta } from './lib/types'
import { Customers } from './screens/Customers'
import { Measure } from './screens/Measure'
import { OrderSlip } from './screens/OrderSlip'
import { Today } from './screens/Today'
import { browserSpeechSupported } from './voice/useVoice'

export default function App() {
  const route = useRoute()
  const [settings, setSettingsState] = useState<Settings>(loadSettings)
  const [meta, setMeta] = useState<Meta | null>(null)
  const [metaError, setMetaError] = useState<string | null>(null)
  const [showSettings, setShowSettings] = useState(false)
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)

  const refreshMeta = useCallback(() => {
    api.meta().then((m) => { setMeta(m); setMetaError(null) }).catch((e: Error) => setMetaError(e.message))
  }, [])
  useEffect(() => { refreshMeta() }, [refreshMeta])
  useEffect(() => { document.documentElement.lang = lang }, [lang])

  const setSettings = useCallback((s: Settings) => { setSettingsState(s); saveSettings(s) }, [])
  const ctx = useMemo(() => ({ settings, setSettings, meta, refreshMeta }), [settings, setSettings, meta, refreshMeta])

  const nav = [
    { key: 'today', icon: Home, label: t('आज', 'Today'), path: '/today' },
    { key: 'measure', icon: Ruler, label: t('नया नाप', 'Measure'), path: '/measure' },
    { key: 'customers', icon: Users, label: t('ग्राहक', 'Customers'), path: '/customers' },
  ]
  const active = route.name === 'order' ? 'today' : route.name

  return (
    <AppContext.Provider value={ctx}>
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-card focus:px-3 focus:py-2">
        {t('मुख्य भाग पर जाएँ', 'Skip to content')}
      </a>
      <header className="no-print sticky top-0 z-40 border-b border-rule bg-paper/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 px-4">
          <button type="button" onClick={() => go('/today')} className="flex items-baseline gap-2" aria-label="Naap home">
            <span className="font-display text-[30px] leading-none text-inkblue">नाप</span>
            <span className="text-[15px] font-semibold tracking-wide text-muted">Naap</span>
          </button>
          <nav className="hidden items-center gap-1 md:flex" aria-label="Main">
            {nav.map((n) => (
              <button key={n.key} type="button" onClick={() => go(n.path)} aria-current={active === n.key ? 'page' : undefined}
                className={`inline-flex min-h-10 items-center gap-2 rounded-full px-4 text-[16px] font-semibold ${active === n.key ? 'bg-ink text-white' : 'text-ink hover:bg-ink/5'}`}>
                <n.icon size={18} />{n.label}
              </button>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <button type="button" onClick={() => setSettings({ ...settings, lang: lang === 'hi' ? 'en' : 'hi' })}
              className="min-h-10 rounded-full border border-rule bg-card px-3 text-[15px] font-semibold" aria-label={t('भाषा बदलें', 'Change language')}>
              {lang === 'hi' ? 'English' : 'हिंदी'}
            </button>
            <button type="button" onClick={() => setShowSettings(true)} className="rounded-full p-2.5 text-ink hover:bg-ink/5" aria-label={t('सेटिंग्स', 'Settings')}>
              <SettingsIcon size={21} />
            </button>
          </div>
        </div>
      </header>

      <main id="main">
        {metaError ? (
          <div className="mx-auto max-w-xl px-4 pt-10">
            <Note tone="warn">{t('Naap सर्वर से जुड़ नहीं पा रहे। ', 'Cannot reach the Naap server. ')}{metaError}</Note>
            <Button className="mt-3" onClick={refreshMeta}>{t('फिर कोशिश करें', 'Try again')}</Button>
          </div>
        ) : !meta ? (
          <p className="mx-auto max-w-xl px-4 pt-10 text-muted">{t('लोड हो रहा है…', 'Loading…')}</p>
        ) : route.name === 'measure' ? (
          <Measure key={`${route.customerId ?? 'new'}-${route.reuse ? 'r' : ''}-${route.garment ?? ''}-${window.location.hash}`} customerId={route.customerId} reuse={route.reuse} garment={route.garment} />
        ) : route.name === 'customers' ? (
          <Customers id={route.id} />
        ) : route.name === 'order' ? (
          <OrderSlip id={route.id} />
        ) : (
          <Today />
        )}
      </main>

      <nav className="no-print fixed inset-x-0 bottom-0 z-40 grid h-16 grid-cols-3 border-t border-rule bg-card md:hidden" aria-label="Main">
        {nav.map((n) => (
          <button key={n.key} type="button" onClick={() => go(n.path)} aria-current={active === n.key ? 'page' : undefined}
            className={`flex flex-col items-center justify-center gap-0.5 text-[13px] font-semibold ${active === n.key ? 'text-inkblue' : 'text-muted'}`}>
            <n.icon size={22} />{n.label}
          </button>
        ))}
      </nav>

      <SettingsSheet open={showSettings} onClose={() => setShowSettings(false)} settings={settings} setSettings={setSettings} meta={meta} />
    </AppContext.Provider>
  )
}

function SettingsSheet({ open, onClose, settings, setSettings, meta }: {
  open: boolean; onClose: () => void; settings: Settings; setSettings: (s: Settings) => void; meta: Meta | null
}) {
  const lang = settings.lang
  const t = (hi: string, en: string) => (lang === 'hi' ? hi : en)
  const p = meta?.providers
  const where = (r?: string) => r === 'browser' ? t('ब्राउज़र में', 'in your browser') : r === 'server' ? t('इसी सर्वर पर', 'on this server') : t('क्लाउड API', 'cloud API')
  const toggle = (k: 'readBack' | 'chime') => setSettings({ ...settings, [k]: !settings[k] })
  return (
    <Sheet open={open} onClose={onClose} title={t('सेटिंग्स', 'Settings')}>
      <div className="space-y-5">
        <fieldset>
          <legend className="mb-2 text-[15px] font-bold">{t('भाषा (बोलना और जवाब)', 'Language (speech and replies)')}</legend>
          <div className="flex gap-2">
            {(['hi', 'en'] as const).map((l) => (
              <button key={l} type="button" onClick={() => setSettings({ ...settings, lang: l })} aria-pressed={lang === l}
                className={`min-h-11 flex-1 rounded-full border text-[16px] font-semibold ${lang === l ? 'border-ink bg-ink text-white' : 'border-rule bg-card'}`}>
                {l === 'hi' ? 'हिंदी / Hinglish' : 'English (India)'}
              </button>
            ))}
          </div>
        </fieldset>
        <div className="space-y-2">
          {([['readBack', t('हर नाप पढ़कर सुनाएँ', 'Read each number back')], ['chime', t('नाप लिखने पर हल्की घंटी', 'Soft chime when a number is written')]] as const).map(([k, label]) => (
            <label key={k} className="flex min-h-11 items-center justify-between gap-3 rounded-xl border border-rule px-4">
              <span className="text-[16px]">{label}</span>
              <input type="checkbox" checked={settings[k]} onChange={() => toggle(k)} className="h-5 w-5 accent-[var(--color-inkblue)]" />
            </label>
          ))}
        </div>
        <label className="block">
          <span className="mb-1 block text-[15px] font-bold">{t('दुकान का नाम (पर्ची और WhatsApp पर)', 'Shop name (slip and WhatsApp)')}</span>
          <input value={settings.shopName} onChange={(e) => setSettings({ ...settings, shopName: e.target.value.slice(0, 40) })}
            className="min-h-11 w-full rounded-xl border border-rule bg-paper px-3 outline-none focus:border-inkblue" />
        </label>
        <section>
          <h3 className="mb-2 text-[15px] font-bold">{t('आवाज़ कौन समझ रहा है', 'What powers the voice')}</h3>
          {p ? (
            <dl className="divide-y divide-rule-soft rounded-xl border border-rule text-[15px]">
              {([['stt', t('सुनना', 'Speech to text')], ['llm', t('समझना', 'Understanding')], ['tts', t('जवाब की आवाज़', 'Voice replies')]] as const).map(([k, label]) => (
                <div key={k} className="px-4 py-2.5">
                  <dt className="text-muted">{label}</dt>
                  <dd className="font-semibold">{p[k].label}{p[k].model ? <span className="font-normal text-muted"> · {p[k].model}</span> : null}
                    <span className="block text-[13px] font-normal text-faint">{where(p[k].runs_on)}{p[k].last_error ? ` · ${t('आखिरी गड़बड़ी', 'last error')}: ${p[k].last_error}` : ''}</span>
                  </dd>
                </div>
              ))}
            </dl>
          ) : null}
          {p && p.stt.id === 'browser-stt' && !browserSpeechSupported() ? (
            <div className="mt-2"><Note tone="warn">{t('इस ब्राउज़र में आवाज़ पहचान नहीं है। Chrome या Edge खोलें, या टाइप करें।', 'This browser has no speech recognition. Use Chrome or Edge, or type.')}</Note></div>
          ) : null}
          <p className="mt-2 text-[13px] text-faint">{t('API कुंजियाँ सिर्फ़ सर्वर की .env फ़ाइल में रहती हैं, ब्राउज़र में कभी नहीं।', 'API keys live only in the server’s .env file, never in the browser.')}</p>
        </section>
        <section className="rounded-xl bg-paper px-4 py-3 text-[14px] text-muted">
          <h3 className="mb-1 font-bold text-ink">{t('निजता', 'Privacy')}</h3>
          <ul className="list-disc space-y-1 pl-5">
            <li>{t('माइक सिर्फ़ टैप करने पर खुलता है और 2½ मिनट चुप रहने पर अपने-आप रुक जाता है।', 'The mic opens only when you tap it, and pauses itself after 2½ minutes of silence.')}</li>
            <li>{t('आवाज़ की रिकॉर्डिंग कहीं सेव नहीं होती। सिर्फ़ सुने गए शब्द ऑर्डर के साथ रखे जाते हैं, ताकि हर नंबर की जाँच हो सके।', 'Audio recordings are never stored. Only the recognised words are kept with the order, so every number can be traced.')}</li>
            <li>{t('Chrome की आवाज़ पहचान, आवाज़ को Google की सेवा पर भेजती है। Sarvam कुंजी होने पर छोटे क्लिप Sarvam AI को जाते हैं।', 'Chrome’s speech recognition sends audio to Google’s speech service. With a Sarvam key, short clips go to Sarvam AI instead.')}</li>
          </ul>
        </section>
        <p className="text-[13px] text-faint">Naap {meta?.version}</p>
      </div>
    </Sheet>
  )
}
