import { fmtMonth } from '../../lib/astro'
import { VIEW_LABEL } from '../../lib/scenes'
import { BTN, FIELD, SEG, segItem as seg } from '../../lib/ui'
import { SPEEDS, useExploreStore } from '../../store/exploreStore'

/** Views, visit A/B pickers, the plus/minus switch, and the player (previous, play/pause, next, speed). */
export default function TimeControls({ p, set, visits, seqLen, step }) {
  const { playing, speed, togglePlay, set: setUi } = useExploreStore()
  const compare = ['blink', 'side', 'diff', 'combine'].includes(p.view)
  const nv = visits.length
  const A = p.a ?? nv - 1
  const B = p.b ?? 0
  const picker = (label, value, key, colour) => (
    <label className="flex min-w-0 items-center gap-1.5 text-sm text-ink-2">
      <span className={`rounded px-1.5 text-xs font-semibold text-bg ${colour}`}>{label}</span>
      <select className={`${FIELD} flex-1`} value={value} onChange={(e) => set({ [key]: +e.target.value })} aria-label={`Visit ${label}`}>
        {visits.map((v, i) => (
          <option key={i} value={i}>
            Visit {i + 1} · {fmtMonth(v.mjd)}
          </option>
        ))}
      </select>
    </label>
  )
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
      <div role="group" aria-label="How to compare" className={`${SEG} grid w-full grid-cols-3 sm:flex sm:w-auto sm:flex-wrap`}>
        {Object.entries(VIEW_LABEL).map(([v, label]) => (
          <button key={v} type="button" aria-pressed={p.view === v} onClick={() => set({ view: v })} className={seg(p.view === v)}>
            {label}
          </button>
        ))}
      </div>
      {compare && nv > 0 && (
        <div className="grid w-full gap-2 min-[440px]:grid-cols-2 sm:flex sm:w-auto sm:gap-4">
          {picker('A', A, 'a', 'bg-time')}
          {picker('B', B, 'b', 'bg-earlier')}
        </div>
      )}
      {p.view === 'combine' && (
        <div role="group" aria-label="Operation" className={`${SEG} flex`}>
          <button type="button" aria-pressed={p.op === 'sub'} onClick={() => set({ op: 'sub' })} className={seg(p.op === 'sub')} title="Show what changed">
            minus
          </button>
          <button type="button" aria-pressed={p.op === 'add'} onClick={() => set({ op: 'add' })} className={seg(p.op === 'add')} title="Add the two visits for a deeper image">
            plus
          </button>
        </div>
      )}
      {seqLen > 1 && (
        <div role="group" aria-label="Player" className="flex w-full items-center gap-1 sm:w-auto">
          <button type="button" className={`${BTN.tool} min-w-11 sm:min-w-8 sm:px-2`} aria-label="Previous (←)" onClick={() => step(-1)}>
            ‹
          </button>
          <button type="button" className={`${BTN.tool} min-w-16 flex-1 sm:flex-none`} aria-label={playing ? 'Pause (space)' : 'Play (space)'} onClick={togglePlay}>
            {playing ? 'Pause' : 'Play'}
          </button>
          <button type="button" className={`${BTN.tool} min-w-11 sm:min-w-8 sm:px-2`} aria-label="Next (→)" onClick={() => step(1)}>
            ›
          </button>
          <label className="ml-2 flex items-center gap-1.5 text-sm text-ink-2">
            Speed
            <select className={FIELD} value={speed} onChange={(e) => setUi({ speed: +e.target.value })}>
              {SPEEDS.map((s, i) => (
                <option key={s.label} value={i}>
                  {s.label}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
    </div>
  )
}
