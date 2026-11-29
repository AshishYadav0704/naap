import { api } from '../lib/api'

/* ------------------------------------------------------------------ chimes */
let audioCtx: AudioContext | null = null

function getCtx(): AudioContext | null {
  try {
    if (!audioCtx) {
      const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      audioCtx = new Ctor()
    }
    if (audioCtx.state === 'suspended') void audioCtx.resume()
    return audioCtx
  } catch {
    return null
  }
}

/** A soft confirmation tone, so the tailor knows a number was written without looking. */
export function chime(kind: 'ok' | 'warn' | 'saved' = 'ok') {
  const ac = getCtx()
  if (!ac) return
  const notes = kind === 'ok' ? [988, 1319] : kind === 'warn' ? [523, 392] : [659, 880, 1319]
  const now = ac.currentTime
  notes.forEach((freq, i) => {
    const osc = ac.createOscillator()
    const gain = ac.createGain()
    osc.type = 'sine'
    osc.frequency.value = freq
    const t = now + i * 0.085
    gain.gain.setValueAtTime(0.0001, t)
    gain.gain.exponentialRampToValueAtTime(kind === 'warn' ? 0.16 : 0.1, t + 0.012)
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.24)
    osc.connect(gain).connect(ac.destination)
    osc.start(t)
    osc.stop(t + 0.26)
  })
}

/* ------------------------------------------------------------------- voice */
let voices: SpeechSynthesisVoice[] = []

function loadVoices() {
  try {
    voices = window.speechSynthesis?.getVoices() ?? []
  } catch {
    voices = []
  }
}

if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
  loadVoices()
  window.speechSynthesis.addEventListener?.('voiceschanged', loadVoices)
}

function pickVoice(lang: string): SpeechSynthesisVoice | undefined {
  const lower = lang.toLowerCase()
  const exact = voices.filter((v) => v.lang?.toLowerCase().replace('_', '-') === lower)
  return (
    exact.find((v) => /google|lekha|kalpana|swara|hemant|neural|natural|premium/i.test(v.name)) ??
    exact[0] ??
    voices.find((v) => v.lang?.toLowerCase().startsWith(lower.slice(0, 2)))
  )
}

export function hasVoiceFor(lang: string): boolean {
  if (!('speechSynthesis' in window)) return false
  loadVoices()
  return !!pickVoice(lang)
}

let currentAudio: HTMLAudioElement | null = null

export function stopSpeaking() {
  try {
    window.speechSynthesis?.cancel()
  } catch { /* ignore */ }
  if (currentAudio) {
    currentAudio.pause()
    currentAudio = null
  }
}

/**
 * Speak a reply. Uses Sarvam's Indian voice when the server has a key,
 * otherwise the browser's own voice. Resolves when speech has finished.
 */
export async function speak(text: string, lang: 'hi-IN' | 'en-IN', useServer: boolean, latinFallback?: string): Promise<'server' | 'browser' | 'none'> {
  if (!text.trim()) return 'none'
  stopSpeaking()
  if (useServer) {
    try {
      const blob = await api.tts(text, lang)
      const url = URL.createObjectURL(blob)
      await new Promise<void>((resolve) => {
        const audio = new Audio(url)
        currentAudio = audio
        const done = () => resolve()
        audio.onended = done
        audio.onerror = done
        audio.play().catch(done)
      })
      URL.revokeObjectURL(url)
      currentAudio = null
      return 'server'
    } catch {
      /* fall back to the browser voice */
    }
  }
  if (!('speechSynthesis' in window)) return 'none'
  loadVoices()
  let say = text
  let sayLang: string = lang
  if (!pickVoice(lang) && lang === 'hi-IN' && latinFallback) {
    // No Hindi voice on this device: an Indian-English voice reads the romanised reply.
    say = latinFallback
    sayLang = 'en-IN'
  }
  return new Promise((resolve) => {
    const u = new SpeechSynthesisUtterance(say)
    u.lang = sayLang
    const v = pickVoice(sayLang)
    try {
      if (v) u.voice = v
    } catch { /* keep the default voice */ }
    u.rate = 1.02
    let finished = false
    const finish = () => {
      if (finished) return
      finished = true
      window.clearTimeout(timer)
      resolve('browser')
    }
    u.onend = finish
    u.onerror = finish
    // Some browsers never fire `end`; never leave the microphone muted for long.
    const timer = window.setTimeout(finish, 1800 + say.length * 85)
    try {
      window.speechSynthesis.speak(u)
    } catch {
      finish()
    }
  })
}
