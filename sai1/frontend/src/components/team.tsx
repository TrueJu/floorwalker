import {
  useCallback,
  useEffect,
  useId,
  useState,
  type FormEvent,
} from 'react'
import { FIELDS, SIGNED_OUT_SHORT } from '../content/ui'
import { send } from './api'

export type TeamState = 'off' | 'locked'

// As rag/handover.py stores it.
type Issue = {
  issue_id: string
  created: string
  question: string
  device_name: string
  citrix_or_local: string
  error_message: string
  location: string
  since: string
  status: string
}
// `signed_out`: the page's sign-in has run out, not a wrong team password.
type Listing =
  | { ok: true; issues: Issue[] }
  | { ok: false; kind?: 'signed_out' }

// The hand-over fields under the question, in the order of pack entry KO-01.
const DETAILS = [
  'device_name',
  'citrix_or_local',
  'error_message',
  'location',
  'since',
] as const

// app.py checks the password on every request, so the list sends it each time.
const listIssues = (password: string) =>
  send<Listing>('issues', { password })

// Kept for the tab: a reload keeps the list open, closing the tab forgets it.
// Storage can be blocked in the browser; the list then asks after a reload.
const KEY = 'floorwalker-team-password'
const stored = {
  get(): string | null {
    try {
      return sessionStorage.getItem(KEY)
    } catch {
      return null
    }
  },
  set(password: string | null) {
    try {
      if (password === null) sessionStorage.removeItem(KEY)
      else sessionStorage.setItem(KEY, password)
    } catch {
      // the list still opens, until the next reload
    }
  },
}

function PasswordForm({ onOpen }: { onOpen: (password: string) => void }) {
  const inputId = useId()
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    const { status, data } = await listIssues(password)
    setBusy(false)
    if (status === 200) onOpen(password)
    else if (data?.ok === false && data.kind === 'signed_out')
      setError(SIGNED_OUT_SHORT)
    else
      setError(
        status === 401 ? 'Wrong password.' : 'Signing in failed. Please try again.',
      )
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <label htmlFor={inputId} className="block font-semibold">
        Team password
      </label>
      <input
        id={inputId}
        type="password"
        name="password"
        autoComplete="current-password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
        required
        className="border-edge bg-card block min-h-11 w-full rounded-xl border px-3 py-2"
      />
      {error && (
        <p role="alert" className="text-bad font-semibold">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={busy}
        className="bg-brand enabled:hover:bg-brand-dark min-h-11 rounded-xl px-5 font-semibold text-white transition-colors disabled:opacity-60 motion-reduce:transition-none"
      >
        Show issues
      </button>
    </form>
  )
}

function Issues({
  password,
  onRefused,
}: {
  password: string
  onRefused: () => void
}) {
  const [issues, setIssues] = useState<Issue[] | null>(null)
  const [note, setNote] = useState('Loading …')
  const [round, setRound] = useState(0)

  useEffect(() => {
    let current = true
    listIssues(password).then(({ status, data }) => {
      if (!current) return
      if (data?.ok) {
        setIssues(data.issues)
        setNote(`${data.issues.length} issue(s), newest first.`)
      } else if (data?.ok === false && data.kind === 'signed_out') {
        setNote(SIGNED_OUT_SHORT)
      } else if (status === 401) {
        onRefused()
      } else {
        setNote('The issues could not be read. Please try again in a minute.')
      }
    })
    return () => {
      current = false
    }
  }, [password, round, onRefused])

  return (
    <>
      <div className="mt-3 flex flex-wrap items-center gap-x-4">
        <p role="status" className="font-semibold">
          {note}
        </p>
        <button
          type="button"
          onClick={() => setRound((n) => n + 1)}
          className="text-brand min-h-11 underline underline-offset-2"
        >
          Refresh
        </button>
      </div>
      {/* One card per issue: a table of nine columns does not fit a phone. */}
      {issues && issues.length > 0 && (
        <ul className="mt-4 space-y-3">
          {issues.map((issue) => (
            <li
              key={issue.issue_id}
              className="border-line bg-card rounded-xl border p-4"
            >
              <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
                <h3 className="font-semibold tabular-nums">{issue.issue_id}</h3>
                <p className="text-muted text-sm">
                  {issue.created.replace('T', ' ').replace('+00:00', '')} UTC ·{' '}
                  {issue.status}
                </p>
              </div>
              <p className="mt-2 break-words whitespace-pre-wrap">
                {issue.question}
              </p>
              <dl className="mt-3 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
                {DETAILS.filter((name) => issue[name]).map((name) => (
                  <div key={name}>
                    <dt className="text-muted">{FIELDS[name]}</dt>
                    <dd className="break-words whitespace-pre-wrap">
                      {issue[name]}
                    </dd>
                  </div>
                ))}
              </dl>
            </li>
          ))}
        </ul>
      )}
    </>
  )
}

/** The project team's list of handed-over issues, behind its own password. */
export function Team({ initial }: { initial: TeamState }) {
  const [password, setPassword] = useState(stored.get)
  const keep = useCallback((value: string | null) => {
    stored.set(value)
    setPassword(value)
  }, [])
  const forget = useCallback(() => keep(null), [keep])

  if (initial === 'off') {
    return <p>The project team&apos;s list is switched off on this server.</p>
  }
  return (
    <>
      <h2 className="text-2xl font-bold tracking-tight">Project team</h2>
      <p className="text-muted mt-1">
        Handed-over issues. Resolve them, inform the user and add a pack entry.
      </p>
      {password === null ? (
        <div className="border-line bg-card mt-5 max-w-md rounded-2xl border p-5">
          <PasswordForm onOpen={keep} />
        </div>
      ) : (
        <Issues password={password} onRefused={forget} />
      )}
    </>
  )
}
