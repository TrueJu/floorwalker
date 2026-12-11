import { useId, useState, type FormEvent } from 'react'
import { SIGN_IN_TEXT, TITLE } from '../content/ui'
import { send } from './api'
import { Mark } from './icons'

/**
 * The card the page shows first when app.py asks for a password
 * (RAG_ACCESS_PASSWORD). The right one sets the cookie, then the page opens.
 */
export function Login({ onSignedIn }: { onSignedIn: () => void }) {
  const inputId = useId()
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    const { status } = await send('login', { password })
    setBusy(false)
    if (status === 200) onSignedIn()
    else
      setError(
        status === 401
          ? 'Wrong password.'
          : status === 429
            ? 'Too many attempts from this network. Please wait a minute.'
            : 'Signing in failed. Please try again.',
      )
  }

  return (
    // In the middle of the screen, a little above it: the card is all there is.
    <main className="mx-auto flex min-h-dvh max-w-md flex-col justify-center px-4 pt-10 pb-[18dvh]">
      <div className="border-line bg-card shadow-lift rounded-2xl border p-6 sm:p-8">
        <Mark className="size-10" />
        <h1 className="mt-4 text-2xl font-bold tracking-tight sm:text-3xl">
          {TITLE}
        </h1>
        <p className="text-muted mt-2 mb-6 text-pretty">{SIGN_IN_TEXT}</p>
        <form onSubmit={submit} className="space-y-3">
          <label htmlFor={inputId} className="block font-semibold">
            Password
          </label>
          <input
            id={inputId}
            type="password"
            name="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            autoFocus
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
            className="bg-brand enabled:hover:bg-brand-dark min-h-11 w-full rounded-xl px-5 font-semibold text-white transition-colors disabled:opacity-60 motion-reduce:transition-none"
          >
            Sign in
          </button>
        </form>
      </div>
    </main>
  )
}
