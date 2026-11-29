import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../lib/api'
import { encodeWav } from './wav'

/**
 * Hands-free listening.
 *
 * browser mode: the browser's speech recogniser (Chrome, Edge, Safari) in
 *   continuous mode, restarted automatically, so the tailor taps once per
 *   fitting and keeps both hands on the tape.
 * server mode: a small voice-activity detector cuts speech into phrases and
 *   sends each phrase as 16 kHz WAV to /api/stt (Sarvam or OpenAI).
 *
 * While the app is speaking a reply, results are ignored so it never hears
 * itself. Listening pauses by itself after a long silence.
 */

export type VoiceState = 'idle' | 'starting' | 'listening' | 'speaking' | 'paused' | 'denied' | 'unsupported' | 'error'

interface Options {
  lang: 'hi-IN' | 'en-IN'
  serverStt: boolean
  onFinal: (text: string, engine: string) => void
  continuous?: boolean
  idleTimeoutMs?: number
}

interface RecognitionResult { isFinal: boolean; 0: { transcript: string } }
interface RecognitionEvent { resultIndex: number; results: ArrayLike<RecognitionResult> }
interface Recognition {
  lang: string
  continuous: boolean
  interimResults: boolean
  maxAlternatives: number
  onresult: ((e: RecognitionEvent) => void) | null
  onerror: ((e: { error: string }) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
  abort(): void
}
type RecognitionCtor = new () => Recognition

function recognitionCtor(): RecognitionCtor | undefined {
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor }
  return w.SpeechRecognition ?? w.webkitSpeechRecognition
}

export function browserSpeechSupported(): boolean {
  return typeof window !== 'undefined' && !!recognitionCtor()
}

export function useVoice(opts: Options) {
  const [state, setState] = useState<VoiceState>('idle')
  const [interim, setInterim] = useState('')
  const [error, setError] = useState<string | null>(null)
  const optsRef = useRef(opts)
  optsRef.current = opts

  const wantRef = useRef(false)
  const mutedRef = useRef(false)
  const recRef = useRef<Recognition | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const ctxRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const procRef = useRef<ScriptProcessorNode | null>(null)
  const lastSpeechRef = useRef(Date.now())
  const networkErrorsRef = useRef(0)

  const supported = opts.serverStt
    ? typeof navigator !== 'undefined' && !!navigator.mediaDevices?.getUserMedia
    : browserSpeechSupported()

  const teardownAudio = useCallback(() => {
    procRef.current?.disconnect()
    procRef.current = null
    analyserRef.current = null
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
    void ctxRef.current?.close().catch(() => undefined)
    ctxRef.current = null
  }, [])

  const stop = useCallback((next: VoiceState = 'idle') => {
    wantRef.current = false
    try {
      recRef.current?.abort()
    } catch { /* already stopped */ }
    recRef.current = null
    teardownAudio()
    setInterim('')
    setState(next)
  }, [teardownAudio])

  const safeStart = (rec: Recognition) => {
    try {
      rec.start()
    } catch {
      /* already running */
    }
  }

  const deliver = useCallback((text: string, engine: string) => {
    lastSpeechRef.current = Date.now()
    setInterim('')
    optsRef.current.onFinal(text, engine)
    if (optsRef.current.continuous === false) stop('idle')
  }, [stop])

  const startBrowser = useCallback(() => {
    const Ctor = recognitionCtor()
    if (!Ctor) return
    const rec = new Ctor()
    rec.lang = optsRef.current.lang
    rec.continuous = optsRef.current.continuous !== false
    rec.interimResults = true
    rec.maxAlternatives = 1
    rec.onresult = (e) => {
      if (mutedRef.current) return
      networkErrorsRef.current = 0
      let partial = ''
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i]
        const text = r[0].transcript.trim()
        if (r.isFinal) {
          if (text) deliver(text, 'browser-stt')
        } else {
          partial += r[0].transcript
        }
      }
      if (partial) {
        lastSpeechRef.current = Date.now()
        setInterim(partial.trim())
      }
    }
    rec.onerror = (e) => {
      if (e.error === 'no-speech' || e.error === 'aborted') return
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
        setError('Microphone permission is blocked. Allow it from the address bar, then tap the mic again.')
        stop('denied')
        return
      }
      if (e.error === 'audio-capture') {
        setError('No microphone was found. Connect one, or type the measurements instead.')
        stop('error')
        return
      }
      if (e.error === 'language-not-supported') {
        setError('This browser cannot recognise this language. Switch language in settings or type instead.')
        stop('error')
        return
      }
      if (e.error === 'network') {
        networkErrorsRef.current += 1
        if (networkErrorsRef.current >= 3) {
          setError('Browser speech needs an internet connection and could not reach its speech service. Type instead, or add a Sarvam key on the server.')
          stop('error')
        }
      }
    }
    rec.onend = () => {
      if (wantRef.current && !mutedRef.current) {
        window.setTimeout(() => {
          if (wantRef.current && !mutedRef.current && recRef.current === rec) safeStart(rec)
        }, 180)
      }
    }
    recRef.current = rec
    safeStart(rec)
  }, [deliver, stop])

  const startServerVad = useCallback((ac: AudioContext, source: MediaStreamAudioSourceNode) => {
    const proc = ac.createScriptProcessor(4096, 1, 1)
    procRef.current = proc
    source.connect(proc)
    proc.connect(ac.destination) // required for onaudioprocess; the output stays silent
    const pre: Float32Array[] = []
    let chunks: Float32Array[] = []
    let speaking = false
    let speechMs = 0
    let silenceMs = 0
    let noise = 0.008
    proc.onaudioprocess = (ev) => {
      if (!wantRef.current || mutedRef.current) return
      const data = new Float32Array(ev.inputBuffer.getChannelData(0))
      let sum = 0
      for (let i = 0; i < data.length; i++) sum += data[i] * data[i]
      const rms = Math.sqrt(sum / data.length)
      const ms = (data.length / ac.sampleRate) * 1000
      const threshold = Math.max(0.015, noise * 2.6)
      if (!speaking) {
        pre.push(data)
        if (pre.length > 3) pre.shift()
        if (rms > threshold) {
          speechMs += ms
          if (speechMs >= 160) {
            speaking = true
            chunks = [...pre]
            silenceMs = 0
            setInterim('…')
          }
        } else {
          speechMs = 0
          noise = noise * 0.95 + rms * 0.05
        }
        return
      }
      chunks.push(data)
      silenceMs = rms < threshold ? silenceMs + ms : 0
      const heldMs = chunks.length * ms
      if (silenceMs >= 850 || heldMs >= 25000) {
        speaking = false
        speechMs = 0
        const wav = encodeWav(chunks, ac.sampleRate)
        chunks = []
        lastSpeechRef.current = Date.now()
        api.stt(wav, optsRef.current.lang)
          .then((r) => {
            if (r.text.trim()) deliver(r.text.trim(), r.provider)
            else setInterim('')
          })
          .catch((err: Error) => {
            setInterim('')
            setError(`Server speech-to-text failed: ${err.message}`)
          })
      }
    }
  }, [deliver])

  const start = useCallback(async () => {
    if (!supported) {
      setState('unsupported')
      setError(optsRef.current.serverStt
        ? 'This browser cannot record audio. Use Chrome, Edge or Safari.'
        : 'This browser has no speech recognition. Use Chrome or Edge, or type the measurements.')
      return
    }
    setError(null)
    setState('starting')
    wantRef.current = true
    mutedRef.current = false
    networkErrorsRef.current = 0
    lastSpeechRef.current = Date.now()
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      })
      if (!wantRef.current) {
        stream.getTracks().forEach((t) => t.stop())
        return
      }
      streamRef.current = stream
      const Ctor = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      const ac = new Ctor()
      ctxRef.current = ac
      const source = ac.createMediaStreamSource(stream)
      const analyser = ac.createAnalyser()
      analyser.fftSize = 256
      analyser.smoothingTimeConstant = 0.6
      source.connect(analyser)
      analyserRef.current = analyser
      if (optsRef.current.serverStt) startServerVad(ac, source)
    } catch (err) {
      const name = (err as DOMException)?.name
      if (name === 'NotAllowedError' || name === 'SecurityError') {
        setError('Microphone permission is blocked. Allow it from the address bar, then tap the mic again.')
        stop('denied')
        return
      }
      if (optsRef.current.serverStt) {
        setError('No microphone is available. Connect one, or type the measurements instead.')
        stop('error')
        return
      }
      // Browser recognition can still work without the waveform.
    }
    if (!optsRef.current.serverStt) startBrowser()
    setState('listening')
  }, [startBrowser, startServerVad, stop, supported])

  /** Mute recognition while the app speaks, then resume. */
  const whileSpeaking = useCallback(async (fn: () => Promise<unknown>) => {
    const listening = wantRef.current
    mutedRef.current = true
    if (listening) setState('speaking')
    if (!optsRef.current.serverStt) {
      try {
        recRef.current?.abort()
      } catch { /* ignore */ }
    }
    try {
      await fn()
    } finally {
      mutedRef.current = false
      if (wantRef.current) {
        if (!optsRef.current.serverStt && recRef.current) {
          const rec = recRef.current
          window.setTimeout(() => wantRef.current && !mutedRef.current && safeStart(rec), 120)
        }
        setState('listening')
      }
    }
  }, [])

  // auto-pause after a long silence, so the mic is never left open by accident
  useEffect(() => {
    const id = window.setInterval(() => {
      const limit = optsRef.current.idleTimeoutMs ?? 120000
      if (wantRef.current && !mutedRef.current && Date.now() - lastSpeechRef.current > limit) {
        stop('paused')
        setError(null)
      }
    }, 4000)
    return () => window.clearInterval(id)
  }, [stop])

  // the browser stops recognition in background tabs; resume on return
  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === 'visible' && wantRef.current && recRef.current && !mutedRef.current) {
        safeStart(recRef.current)
      }
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => document.removeEventListener('visibilitychange', onVisible)
  }, [])

  // language change while listening: restart the recogniser
  useEffect(() => {
    if (wantRef.current && recRef.current && !opts.serverStt) {
      try {
        recRef.current.abort()
      } catch { /* ignore */ }
      recRef.current = null
      startBrowser()
    }
  }, [opts.lang, opts.serverStt, startBrowser])

  useEffect(() => () => {
    wantRef.current = false
    try {
      recRef.current?.abort()
    } catch { /* ignore */ }
    teardownAudio()
  }, [teardownAudio])

  return {
    state,
    interim,
    error,
    supported,
    listening: state === 'listening' || state === 'speaking' || state === 'starting',
    start,
    stop,
    whileSpeaking,
    getAnalyser: () => analyserRef.current,
    clearError: () => setError(null),
  }
}
