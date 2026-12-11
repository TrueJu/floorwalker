import { useId, useState } from 'react'
import { NEW_CHAT, TITLE } from '../content/ui'
import { Ask } from './ask'
import { useChats } from './chats'
import { Mark, PlusIcon } from './icons'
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
 * screen. On a wide screen the home view shows the box under the welcome
 * instead (ask.tsx). The mark and the name lead back to the home view.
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
  const chats = useChats()

  const home = () => {
    setTab('ask')
    chats.show(null)
  }

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="border-line bg-paper/95 sticky top-0 z-10 border-b pt-[env(safe-area-inset-top)] backdrop-blur">
        <div className="mx-auto flex w-full max-w-3xl items-center gap-1 px-4 py-2 sm:gap-1.5">
          <h1 className="mr-auto min-w-0 text-lg font-bold tracking-tight">
            <button
              type="button"
              onClick={home}
              title="Home"
              className="flex min-h-11 max-w-full items-center gap-2 rounded-lg"
            >
              {/* Not on the narrowest phones: there the bar has room for the name only. */}
              <Mark className="hidden size-6 shrink-0 min-[375px]:block sm:size-7" />
              <span className="truncate">{TITLE}</span>
            </button>
          </h1>
          {/* Icon only and narrow on a phone, so the name still fits. */}
          {tab === 'ask' && chats.current && (
            <button
              type="button"
              onClick={home}
              title={NEW_CHAT}
              className="text-brand hover:bg-note flex min-h-11 shrink-0 items-center gap-1.5 rounded-lg px-1.5 text-sm font-semibold transition-colors motion-reduce:transition-none sm:px-2.5"
            >
              <PlusIcon />
              <span className="sr-only sm:not-sr-only">{NEW_CHAT}</span>
            </button>
          )}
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
          <Ask ready={ready} chats={chats} />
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
