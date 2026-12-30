import ExplorePage from './ExplorePage'

/**
 * The picture alone, for iframes on other sites: no top bar, controls or details panel. It reads the same
 * address settings as Explore (target, view, visits, colours, zoom), so any Explore link works here too.
 */
export default function EmbedPage() {
  return <ExplorePage embed />
}
