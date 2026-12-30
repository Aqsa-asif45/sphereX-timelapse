/**
 * Shared styles, so the same thing looks the same on every page. On phones controls are taller (easier to
 * tap) and text fields use 16 px text (smaller makes iPhones zoom the page in when a field is opened).
 */

/** Page widths: reading pages, and the wider Explore workspace. The top bar and footer follow the page. */
export const PAGE = 'mx-auto w-full max-w-7xl px-4 sm:px-6'
export const PAGE_WIDE = 'mx-auto w-full max-w-[1600px] px-4 sm:px-6'
export const pageFor = (pathname) => (pathname === '/explore' ? PAGE_WIDE : PAGE)

/** Page title and section title. */
export const H1 = 'text-3xl font-semibold tracking-tight sm:text-4xl'
export const H2 = 'text-2xl font-semibold tracking-tight sm:text-3xl'

/**
 * Buttons, so every action looks like a button (and links stay for navigation inside text).
 * Use on <button>, on <Link> that acts as a button, and on external links to files.
 */
const base =
  'inline-flex shrink-0 items-center justify-center gap-1.5 whitespace-nowrap transition disabled:cursor-not-allowed disabled:opacity-40'

export const BTN = {
  /** the main action of a view (amber) */
  primary: `${base} rounded-full bg-time px-5 py-2.5 text-sm font-semibold text-bg hover:brightness-110 sm:py-2`,
  /** a second action next to a primary one */
  secondary: `${base} rounded-full border border-ctl bg-bg-2/60 px-5 py-2.5 text-sm text-ink backdrop-blur hover:border-ink-3 hover:bg-hover sm:py-2`,
  /** a control in a toolbar or panel */
  tool: `${base} rounded-ctl border border-ctl bg-raised px-3 py-2 text-sm text-ink hover:border-ink-3 hover:bg-hover sm:py-1`,
  /** a small action inside a panel or a line of text */
  small: `${base} rounded-ctl border border-ctl bg-raised px-3 py-1.5 text-xs font-medium text-ink hover:border-ink-3 hover:bg-hover sm:px-2.5 sm:py-1`,
  /** a small action that removes something */
  danger: `${base} rounded-ctl border border-danger/50 bg-raised px-3 py-1.5 text-xs font-medium text-danger hover:bg-danger/10 sm:px-2.5 sm:py-1`,
}
/** a tool button that is switched on */
export const TOOL_ON = 'border-focus! bg-focus/15!'

/** Drop-down lists and small text fields. */
export const FIELD =
  'min-w-0 rounded-ctl border border-ctl bg-raised px-2 py-2 text-base text-ink sm:py-1 sm:text-sm'

/** A row of joined choices (modes, views): the frame, and one choice in it. */
export const SEG = 'rounded-ctl border border-ctl p-0.5'
export const segItem = (on) =>
  `rounded-[4px] px-2 py-2 text-sm sm:px-3 sm:py-1 ${on ? 'bg-focus/20 text-ink' : 'text-ink-2 hover:text-ink'}`
