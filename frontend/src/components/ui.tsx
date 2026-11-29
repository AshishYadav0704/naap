import { X } from 'lucide-react'
import { useEffect, useRef, type ButtonHTMLAttributes, type ReactNode } from 'react'
import type { Lang, Status } from '../lib/types'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'tape'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-inkblue text-white hover:bg-inkblue-dark disabled:bg-inkblue/40',
  secondary: 'bg-card text-ink border border-rule hover:border-ink/40 disabled:text-faint',
  ghost: 'text-ink hover:bg-ink/5 disabled:text-faint',
  danger: 'bg-card text-redpen border border-redpen/40 hover:bg-redpen-soft',
  tape: 'bg-tape text-ink hover:bg-tape-deep disabled:opacity-50',
}

export function Button({ variant = 'secondary', className = '', children, ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type="button"
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-full px-4 text-[16px] font-semibold transition-colors disabled:cursor-not-allowed ${VARIANTS[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  )
}

export function Sheet({ open, onClose, title, children, footer, labelledBy }: {
  open: boolean
  onClose: () => void
  title: ReactNode
  children: ReactNode
  footer?: ReactNode
  labelledBy?: string
}) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!open) return
    const prev = document.activeElement as HTMLElement | null
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    window.setTimeout(() => ref.current?.querySelector<HTMLElement>('[data-autofocus], button, input')?.focus(), 30)
    return () => {
      window.removeEventListener('keydown', onKey)
      prev?.focus?.()
    }
  }, [open, onClose])
  if (!open) return null
  const id = labelledBy ?? 'sheet-title'
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink/40 p-0 sm:items-center sm:p-6" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div ref={ref} role="dialog" aria-modal="true" aria-labelledby={id} className="max-h-[92vh] w-full overflow-y-auto rounded-t-2xl bg-card shadow-2xl sm:max-w-lg sm:rounded-2xl">
        <div className="flex items-center justify-between border-b border-rule-soft px-5 py-4">
          <h2 id={id} className="text-xl font-bold">{title}</h2>
          <button type="button" onClick={onClose} className="rounded-full p-2 text-muted hover:bg-ink/5" aria-label="Close">
            <X size={20} />
          </button>
        </div>
        <div className="px-5 py-4">{children}</div>
        {footer ? <div className="flex flex-wrap justify-end gap-2 border-t border-rule-soft px-5 py-4">{footer}</div> : null}
      </div>
    </div>
  )
}

export const STATUS_LABEL: Record<Status, { hi: string; en: string }> = {
  measured: { hi: 'नाप हुआ', en: 'Measured' },
  cutting: { hi: 'कटिंग', en: 'Cutting' },
  stitching: { hi: 'सिलाई', en: 'Stitching' },
  ready: { hi: 'तैयार', en: 'Ready' },
  delivered: { hi: 'दे दिया', en: 'Delivered' },
}
export const STATUS_ORDER: Status[] = ['measured', 'cutting', 'stitching', 'ready', 'delivered']

export function StatusSteps({ status, lang }: { status: Status; lang: Lang }) {
  const at = STATUS_ORDER.indexOf(status)
  return (
    <div className="flex items-center gap-1.5" aria-label={STATUS_LABEL[status][lang]}>
      {STATUS_ORDER.map((s, i) => (
        <span
          key={s}
          title={STATUS_LABEL[s][lang]}
          className={`h-1.5 w-5 rounded-full ${i <= at ? (status === 'ready' || status === 'delivered' ? 'bg-thread' : 'bg-inkblue') : 'bg-rule'}`}
        />
      ))}
      <span className={`ml-1.5 text-[14px] font-semibold ${status === 'ready' ? 'text-thread' : status === 'delivered' ? 'text-faint' : 'text-ink'}`}>
        {STATUS_LABEL[status][lang]}
      </span>
    </div>
  )
}

export function Note({ tone = 'info', children }: { tone?: 'info' | 'warn' | 'ok'; children: ReactNode }) {
  const cls = tone === 'warn' ? 'border-redpen/30 bg-redpen-soft text-redpen' : tone === 'ok' ? 'border-thread/30 bg-thread-soft text-thread' : 'border-rule bg-paper text-muted'
  return <div role={tone === 'warn' ? 'alert' : 'status'} className={`rounded-xl border px-4 py-3 text-[15px] ${cls}`}>{children}</div>
}

export function waLink(phone: string | null | undefined, text: string): string {
  const digits = (phone ?? '').replace(/\D/g, '')
  const to = digits.length === 10 ? `91${digits}` : digits
  return `https://wa.me/${to}?text=${encodeURIComponent(text)}`
}
