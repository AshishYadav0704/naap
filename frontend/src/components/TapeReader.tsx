import { inches } from '../lib/format'

const INCH = 54 // px per inch on screen
const LENGTH = 62 // inches printed on the tape

interface Props {
  value: number | null
  label: string
  sublabel?: string
  flagged?: boolean
  nextLabel?: string | null
  emptyText: string
  nextText: string
  seq?: number
}

/**
 * The signature element: a tailor's measuring tape that slides so the spoken
 * value sits under the red reading line, the way the tailor reads it by eye.
 */
export function TapeReader({ value, label, sublabel, flagged, nextLabel, emptyText, nextText, seq }: Props) {
  const v = Math.max(0, Math.min(LENGTH - 1, value ?? 0))
  return (
    <section
      aria-label="Last measurement"
      className="rounded-[var(--radius-card)] border border-rule bg-card px-5 pt-4 pb-5"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          {value === null ? (
            <p className="text-lg text-muted">{emptyText}</p>
          ) : (
            <>
              <p className="text-[15px] font-medium text-muted">
                {label}
                {sublabel ? <span className="ml-2 text-faint">{sublabel}</span> : null}
              </p>
              <p
                key={seq}
                className={`ink-in num font-semibold leading-none ${flagged ? 'text-redpen' : 'text-inkblue'}`}
                style={{ fontSize: 'clamp(44px, 7vw, 64px)' }}
                aria-live="polite"
              >
                {inches(value)}
                <span className="ml-1.5 text-xl font-medium text-faint">in</span>
              </p>
            </>
          )}
        </div>
        {nextLabel ? (
          <div className="shrink-0 text-right">
            <p className="text-[13px] text-faint">{nextText}</p>
            <p className="text-xl font-semibold text-ink">{nextLabel}</p>
          </div>
        ) : null}
      </div>

      <div className="relative mt-4 h-[62px] overflow-hidden rounded-md bg-paper" aria-hidden="true">
        <div
          className="tape-move absolute top-0 bottom-0 transition-transform duration-700"
          style={{
            width: LENGTH * INCH,
            left: '50%',
            transform: `translateX(${-v * INCH}px)`,
            transitionTimingFunction: 'var(--ease-tape)',
          }}
        >
          <div className="tape-strip absolute inset-0 rounded-sm" style={{ ['--inch' as string]: `${INCH}px` }} />
          {Array.from({ length: LENGTH }, (_, i) => (
            <span
              key={i}
              className={`num absolute bottom-1.5 -translate-x-1/2 text-[15px] font-semibold ${i % 5 === 0 ? 'text-redpen' : 'text-ink/80'}`}
              style={{ left: i * INCH }}
            >
              {i}
            </span>
          ))}
        </div>
        <div className="pointer-events-none absolute inset-y-0 left-1/2 w-[2px] -translate-x-1/2 bg-redpen" />
        <div className="pointer-events-none absolute left-1/2 top-0 h-0 w-0 -translate-x-1/2 border-x-[6px] border-t-[7px] border-x-transparent border-t-redpen" />
        <div className="pointer-events-none absolute inset-y-0 left-0 w-10 bg-gradient-to-r from-card to-transparent" />
        <div className="pointer-events-none absolute inset-y-0 right-0 w-10 bg-gradient-to-l from-card to-transparent" />
      </div>
    </section>
  )
}
