import { Delete } from 'lucide-react'
import { useEffect, useState } from 'react'
import { inches } from '../lib/format'
import { Button, Sheet } from './ui'

/** Manual entry: the fallback when speech is not possible or a number needs a fix. */
export function Keypad({ open, title, initial, onClose, onSave, onClear, lang }: {
  open: boolean
  title: string
  initial?: number
  onClose: () => void
  onSave: (v: number) => void
  onClear?: () => void
  lang: 'hi' | 'en'
}) {
  const [text, setText] = useState('')
  useEffect(() => {
    if (open) setText(initial !== undefined ? String(initial) : '')
  }, [open, initial])
  const value = Number(text)
  const valid = text !== '' && Number.isFinite(value) && value > 0 && value < 200
  const press = (k: string) => {
    if (k === 'back') return setText((t) => t.slice(0, -1))
    if (['¼', '½', '¾'].includes(k)) {
      const whole = Math.floor(Number(text) || 0)
      const frac = k === '¼' ? 0.25 : k === '½' ? 0.5 : 0.75
      return setText(String(whole + frac))
    }
    if (k === '.' && text.includes('.')) return
    setText((t) => (t.length >= 6 ? t : t + k))
  }
  const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '.', '0', 'back']
  return (
    <Sheet
      open={open}
      onClose={onClose}
      title={title}
      footer={
        <>
          {onClear ? <Button variant="ghost" onClick={onClear}>{lang === 'hi' ? 'खाली करें' : 'Clear'}</Button> : null}
          <Button variant="primary" disabled={!valid} onClick={() => valid && onSave(value)}>
            {lang === 'hi' ? 'लिखें' : 'Save value'}
          </Button>
        </>
      }
    >
      <p className="num mb-4 rounded-xl border border-rule bg-paper px-4 py-3 text-right text-4xl font-semibold text-inkblue" aria-live="polite">
        {text ? inches(value) || text : '—'} <span className="text-lg text-faint">in</span>
      </p>
      <div className="mb-3 grid grid-cols-3 gap-2">
        {['¼', '½', '¾'].map((k) => (
          <button key={k} type="button" onClick={() => press(k)} className="h-12 rounded-xl border border-tape-deep/50 bg-tape-soft text-2xl font-semibold">
            {k}
          </button>
        ))}
      </div>
      <div className="grid grid-cols-3 gap-2">
        {keys.map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => press(k)}
            aria-label={k === 'back' ? 'Delete' : k}
            className="num flex h-14 items-center justify-center rounded-xl border border-rule bg-card text-2xl font-semibold hover:border-ink/40"
          >
            {k === 'back' ? <Delete size={22} /> : k}
          </button>
        ))}
      </div>
    </Sheet>
  )
}
