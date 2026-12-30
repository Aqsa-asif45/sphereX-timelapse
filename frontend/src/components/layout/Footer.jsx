import { Link, useLocation } from 'react-router'
import { pageFor } from '../../lib/ui'

/** One line on every page: what the data is, and where the full credits are (the Methods page). */
export default function Footer() {
  const { pathname } = useLocation()
  return (
    <footer className="border-t border-line/70 text-xs text-ink-2">
      <div className={`${pageFor(pathname)} flex items-center justify-between gap-4 py-3`}>
        <p>Real NASA SPHEREx data</p>
        {pathname !== '/about' && (
          <Link to="/about" className="shrink-0 rounded-ctl py-1 transition hover:text-ink">
            Methods and credits <span aria-hidden="true">→</span>
          </Link>
        )}
      </div>
    </footer>
  )
}
