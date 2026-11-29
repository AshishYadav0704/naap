import { createContext, useContext } from 'react'
import type { Lang, Meta } from './types'

export interface Settings {
  lang: Lang
  readBack: boolean
  chime: boolean
  shopName: string
}

export const DEFAULT_SETTINGS: Settings = { lang: 'hi', readBack: true, chime: true, shopName: 'Naap Tailors' }

const KEY = 'naap.settings.v1'

export function loadSettings(): Settings {
  try {
    const raw = window.localStorage.getItem(KEY)
    if (raw) return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) }
  } catch { /* storage unavailable: use defaults */ }
  return DEFAULT_SETTINGS
}

export function saveSettings(s: Settings) {
  try { window.localStorage.setItem(KEY, JSON.stringify(s)) } catch { /* ignore */ }
}

export interface AppContextValue {
  settings: Settings
  setSettings: (s: Settings) => void
  meta: Meta | null
  refreshMeta: () => void
}

export const AppContext = createContext<AppContextValue | null>(null)

export function useApp(): AppContextValue {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('AppContext missing')
  return ctx
}
