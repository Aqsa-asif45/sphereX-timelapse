import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import * as api from '../../lib/api'
import { BTN } from '../../lib/ui'

/**
 * Search by star name or coordinates; suggests the five challenge targets. Submitting opens Explore.
 * @param {{ initial?: string, big?: boolean, id?: string }} props
 */
export default function SearchBox({ initial = '', big = false, id = 'search' }) {
  const [q, setQ] = useState(initial)
  const navigate = useNavigate()
  const targets = useQuery({
    queryKey: ['targets'],
    queryFn: ({ signal }) => api.targets(signal),
    staleTime: Infinity,
  })

  const submit = (e) => {
    e.preventDefault()
    const text = q.trim()
    if (text) navigate(`/explore?q=${encodeURIComponent(text)}`)
  }

  return (
    <form
      role="search"
      onSubmit={submit}
      className={`flex w-full min-w-0 gap-2 ${big ? 'max-w-xl flex-col sm:flex-row' : 'max-w-md'}`}
    >
      <label htmlFor={id} className="sr-only">
        Star name or sky coordinates
      </label>
      <input
        id={id}
        list={`${id}-targets`}
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder={big ? 'Star name or coordinates' : 'Search a star'}
        autoComplete="off"
        spellCheck={false}
        className={`min-w-0 rounded-full border border-ctl bg-bg-2 px-4 text-base text-ink placeholder:text-ink-3 ${big ? 'py-3 sm:flex-1' : 'flex-1 py-1.5 sm:text-sm'}`}
      />
      <datalist id={`${id}-targets`}>
        {(targets.data ?? []).map((t) => (
          <option key={t.slug} value={t.name} />
        ))}
      </datalist>
      <button
        type="submit"
        className={`${BTN.primary} ${big ? 'py-3! text-base!' : 'px-4!'}`}
      >
        {big ? 'Explore the sky' : 'Go'}
      </button>
    </form>
  )
}
