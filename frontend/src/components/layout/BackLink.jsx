import { Link, useNavigate } from 'react-router'

/**
 * "Back" at the top of every page except Home: the page you came from, at the place you left it. When this
 * page was opened directly (a shared link, a new tab) there is nothing to go back to, so it opens `to`.
 * Changing the view on Explore never adds a step, so one press always leaves the star.
 */
export default function BackLink({ to = '/' }) {
  const navigate = useNavigate()
  const onClick = (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey || !(window.history.state?.idx > 0)) return
    e.preventDefault()
    navigate(-1)
  }
  return (
    <Link
      to={to}
      onClick={onClick}
      className="-ml-2 inline-flex items-center gap-1.5 self-start rounded-ctl px-2 py-1.5 text-sm text-ink-2 transition hover:bg-hover hover:text-ink"
    >
      <span aria-hidden="true">←</span> Back
    </Link>
  )
}
