import { Loader2, Mic, MicOff, Pause, Volume2 } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { VoiceState } from '../voice/useVoice'

export function Waveform({ getAnalyser, active }: { getAnalyser: () => AnalyserNode | null; active: boolean }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    const bars = 28
    const data = new Uint8Array(128)
    let raf = 0
    const draw = () => {
      const dpr = window.devicePixelRatio || 1
      const w = canvas.clientWidth
      const h = canvas.clientHeight
      if (canvas.width !== w * dpr) {
        canvas.width = w * dpr
        canvas.height = h * dpr
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.clearRect(0, 0, w, h)
      const analyser = getAnalyser()
      if (analyser && active) analyser.getByteFrequencyData(data)
      const gap = 3
      const bw = (w - gap * (bars - 1)) / bars
      for (let i = 0; i < bars; i++) {
        const v = analyser && active ? data[Math.min(data.length - 1, 2 + i * 2)] / 255 : 0
        const bh = Math.max(3, (reduce ? 0.15 : v) * h)
        ctx.fillStyle = active ? '#1a1c23' : '#c4cad4'
        const x = i * (bw + gap)
        ctx.beginPath()
        ctx.roundRect?.(x, (h - bh) / 2, bw, bh, 2) ?? ctx.rect(x, (h - bh) / 2, bw, bh)
        ctx.fill()
      }
      if (active && !reduce) raf = requestAnimationFrame(draw)
    }
    draw()
    return () => cancelAnimationFrame(raf)
  }, [getAnalyser, active])
  return <canvas ref={canvasRef} className="h-10 w-full" aria-hidden="true" />
}

interface MicProps {
  state: VoiceState
  onClick: () => void
  labels: Record<'idle' | 'listening' | 'speaking' | 'paused' | 'blocked' | 'starting', string>
  size?: 'lg' | 'md'
}

export function MicButton({ state, onClick, labels, size = 'lg' }: MicProps) {
  const dim = size === 'lg' ? 'h-[76px] w-[76px]' : 'h-14 w-14'
  const listening = state === 'listening'
  const speaking = state === 'speaking'
  const blocked = state === 'denied' || state === 'unsupported' || state === 'error'
  const label = state === 'starting' ? labels.starting : listening ? labels.listening : speaking ? labels.speaking
    : state === 'paused' ? labels.paused : blocked ? labels.blocked : labels.idle
  const cls = listening
    ? 'bg-tape text-ink listening-ring'
    : speaking
      ? 'bg-inkblue-soft text-inkblue'
      : blocked
        ? 'bg-card text-redpen border-2 border-redpen/50'
        : 'bg-inkblue text-white hover:bg-inkblue-dark'
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={listening || speaking}
      aria-label={label}
      className={`relative flex shrink-0 items-center justify-center rounded-full transition-colors ${dim} ${cls}`}
    >
      {state === 'starting' ? <Loader2 className="animate-spin" size={30} />
        : speaking ? <Volume2 size={30} />
          : listening ? <Pause size={30} />
            : blocked ? <MicOff size={30} /> : <Mic size={32} />}
    </button>
  )
}
