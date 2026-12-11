import { useId, useState } from 'react'
import { TITLE } from '../content/ui'
import { Ask } from './ask'
import { Mark } from './icons'
import { Team, type TeamState } from './team'

const TABS = [
  { key: 'ask', label: 'Ask' },
  { key: 'team', label: 'Project team' },
] as const
type TabKey = (typeof TABS)[number]['key']

/**
 * The two tabs: users ask, and the project team reads the handed-over
 * issues. Laid out for a phone first: one slim bar on top, the
 * conversation in the middle, and the question box at the bottom of the
 * screen. On a wide screen the first screen shows the box under the welcome
 * instead (ask.tsx).
 */
export function Assistant({
  ready,
  team,
}: {
  ready: boolean
  team: TeamState
}) {
  const tabsId = useId()
  const [tab, setTab] = useState<TabKey>('ask')

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="border-line bg-paper/95 sticky top-0 z-10 border-b pt-[env(safe-area-inset-top)] backdrop-blur">
        <div className="mx-auto flex w-full max-w-3xl items-center gap-1.5 px-4 py-2">
          <h1 className="mr-auto flex min-w-0 items-center gap-2 text-lg font-bold tracking-tight">
            {/* Not on the narrowest phones: there the bar has room for the name only. */}
            <Mark className="hidden size-6 shrink-0 min-[375px]:block sm:size-7" />
            <span className="truncate">{TITLE}</span>
          </h1>
          <div
            role="tablist"
            aria-label="Floorwalker"
            className="bg-line/50 flex shrink-0 rounded-xl p-1"
          >
            {TABS.map(({ key, label }) => (
              <button
                key={key}
                type="button"
                role="tab"
                id={`${tabsId}-${key}-tab`}
                aria-selected={tab === key}
                aria-controls={`${tabsId}-${key}-panel`}
                onClick={() => setTab(key)}
                className={`min-h-9 rounded-lg px-2.5 text-sm font-semibold transition-colors motion-reduce:transition-none ${
                  tab === key
                    ? 'bg-card shadow-sm'
                    : 'text-muted hover:text-ink'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </header>

      {/* Both panels stay mounted, so a tab change keeps the conversation. */}
      <main className="flex flex-1 flex-col">
        <section
          role="tabpanel"
          id={`${tabsId}-ask-panel`}
          aria-labelledby={`${tabsId}-ask-tab`}
          hidden={tab !== 'ask'}
          className={tab === 'ask' ? 'flex flex-1 flex-col' : undefined}
        >
          <Ask ready={ready} />
        </section>
        <section
          role="tabpanel"
          id={`${tabsId}-team-panel`}
          aria-labelledby={`${tabsId}-team-tab`}
          hidden={tab !== 'team'}
          className="mx-auto w-full max-w-3xl px-4 py-6"
        >
          <Team initial={team} />
        </section>
      </main>
    </div>
  )
}
