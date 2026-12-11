import { useEffect, useId, useRef, useState, type FormEvent } from 'react'
import { CITRIX_OR_LOCAL, FIELDS, HANDOVER_BUTTON } from '../content/ui'
import { MAX_CHARS } from '../lib/shared'
import { send } from './api'

type Result = { ok: true; id: string } | { ok: false }

// The fields after "Citrix or local", in the order of pack entry KO-01.
const LATER_FIELDS = ['error_message', 'location', 'since'] as const

const failure = (status: number): string =>
  status === 401
    ? 'Not handed over: you are signed out. Reload the page and sign in again.'
    : status === 429
      ? 'Not handed over: too many requests from this network. Please try again in a minute.'
      : status === 400
        ? 'Not handed over: the question is empty or a field is too long.'
        : 'Not handed over: the issue could not be stored. Please try again in a minute.'

const BUTTON =
  'bg-brand enabled:hover:bg-brand-dark min-h-11 rounded-xl px-5 font-semibold text-white transition-colors disabled:opacity-60 motion-reduce:transition-none'

/**
 * The hand-over under a reply that offers it: first one button, then the
 * form, then the issue number, which is kept with the chat.
 */
export function Handover({
  question,
  issue,
  onDone,
}: {
  question: string
  issue?: string
  onDone: (issue: string) => void
}) {
  const [open, setOpen] = useState(false)

  if (issue) {
    return (
      <p
        role="status"
        className="border-line bg-card text-ok animate-rise rounded-xl border px-4 py-3 font-semibold motion-reduce:animate-none"
      >
        Handed over to the project team as {issue}. Please keep this number.
      </p>
    )
  }
  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className={BUTTON}>
        {HANDOVER_BUTTON}
      </button>
    )
  }
  return (
    <HandoverForm
      question={question}
      onDone={onDone}
      onCancel={() => setOpen(false)}
    />
  )
}

/**
 * The user confirms a short issue for the project team. Only the question is
 * required: a user may not know, say, the device name.
 */
function HandoverForm({
  question,
  onDone,
  onCancel,
}: {
  question: string
  onDone: (issue: string) => void
  onCancel: () => void
}) {
  const formId = useId()
  const [values, setValues] = useState({
    question,
    device_name: '',
    citrix_or_local: '',
    error_message: '',
    location: '',
    since: '',
  })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const set = (name: keyof typeof values) => (value: string) =>
    setValues((all) => ({ ...all, [name]: value }))

  // The form opens under the reply: bring all of it into view, and on a
  // computer put the cursor in the first empty field. Not on a phone, where
  // the keyboard would cover the form before the user has read it.
  const form = useRef<HTMLFormElement>(null)
  const firstEmpty = useRef<HTMLInputElement>(null)
  useEffect(() => {
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    form.current?.scrollIntoView({
      block: 'nearest',
      behavior: calm ? 'auto' : 'smooth',
    })
    if (window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      firstEmpty.current?.focus({ preventScroll: true })
    }
  }, [])

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    const { status, data } = await send<Result>('handover', values)
    setBusy(false)
    if (data?.ok) onDone(data.id)
    else setError(failure(status))
  }

  const input =
    'border-edge bg-card mt-1 block min-h-11 w-full rounded-xl border px-3 py-2'
  return (
    // Short fields share a row where there is room for two.
    <form
      ref={form}
      onSubmit={submit}
      className="border-line bg-card animate-rise grid scroll-mt-20 scroll-mb-32 gap-4 rounded-2xl border p-4 motion-reduce:animate-none sm:grid-cols-2 sm:p-5"
    >
      <p className="sm:col-span-2">
        <strong>Hand over to the project team.</strong> These are the details IT
        needs (pack entry KO-01). Leave a field empty if you do not know it.
      </p>
      <div className="sm:col-span-2">
        <label htmlFor={`${formId}-question`} className="font-semibold">
          Your question
        </label>
        <textarea
          id={`${formId}-question`}
          value={values.question}
          onChange={(event) => set('question')(event.target.value)}
          maxLength={MAX_CHARS}
          required
          rows={3}
          className={input}
        />
      </div>
      <div>
        <label htmlFor={`${formId}-device_name`} className="font-semibold">
          {FIELDS.device_name}
        </label>
        <input
          ref={firstEmpty}
          id={`${formId}-device_name`}
          value={values.device_name}
          onChange={(event) => set('device_name')(event.target.value)}
          maxLength={MAX_CHARS}
          autoComplete="off"
          className={input}
        />
      </div>
      <fieldset>
        <legend className="font-semibold">{FIELDS.citrix_or_local}</legend>
        <div className="mt-1 flex flex-wrap gap-2">
          {CITRIX_OR_LOCAL.map((option) => (
            <label
              key={option}
              className="border-edge has-checked:border-brand has-checked:bg-note flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border px-3 transition-colors motion-reduce:transition-none"
            >
              <input
                type="radio"
                className="accent-brand"
                name={`${formId}-citrix_or_local`}
                value={option}
                checked={values.citrix_or_local === option}
                onChange={() => set('citrix_or_local')(option)}
              />
              {option}
            </label>
          ))}
        </div>
      </fieldset>
      {LATER_FIELDS.map((name) => (
        <div
          key={name}
          className={name === 'error_message' ? 'sm:col-span-2' : undefined}
        >
          <label htmlFor={`${formId}-${name}`} className="font-semibold">
            {FIELDS[name]}
          </label>
          <input
            id={`${formId}-${name}`}
            value={values[name]}
            onChange={(event) => set(name)(event.target.value)}
            maxLength={MAX_CHARS}
            autoComplete="off"
            className={input}
          />
        </div>
      ))}
      {error && (
        <p role="alert" className="text-bad font-semibold sm:col-span-2">
          {error}
        </p>
      )}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 sm:col-span-2">
        <button type="submit" disabled={busy} className={BUTTON}>
          {busy ? 'Handing over …' : 'Confirm and hand over'}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="text-brand min-h-11 underline underline-offset-2"
        >
          Cancel
        </button>
      </div>
    </form>
  )
}
