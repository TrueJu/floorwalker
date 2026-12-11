import {
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react'
import {
  BUSY_TEXT,
  ERROR_TEXT,
  EXAMPLES,
  EXAMPLES_LABEL,
  HANDOVER_TEXT,
  HELP_TITLE,
  INTRO_LEAD,
  INTRO_STEPS,
  INTRO_TEXT,
  NOTICE,
  NOT_RATED_TEXT,
  NOT_SET_UP,
  OUT_OF_SCOPE_TEXT,
  RATED_TEXT,
  RATING_LABEL,
  SIGNED_OUT_TEXT,
  SOURCES_LABEL,
  WAITING_TEXT,
  WELCOME_TEXT,
  type Note,
  WELCOME_TITLE,
} from '../content/ui'
import { MAX_CHARS } from '../lib/shared'
import { send } from './api'
import { ChatList } from './chat-list'
import type { Answer, Chats, Source, Turn } from './chats'
import { Handover } from './handover-form'
import { ArrowIcon, BusyIcon, ChevronIcon, SendIcon, ThumbIcon } from './icons'
import { languageOf } from '../lib/language'
import { Inline, RichText } from './rich-text'

type Fixed = Exclude<Answer, { kind: 'answer' }>
const NO_TURNS: Turn[] = []

const NOTES: Record<Exclude<Fixed['kind'], 'not_set_up'>, Note> = {
  handover: HANDOVER_TEXT,
  out_of_scope: OUT_OF_SCOPE_TEXT,
  busy: BUSY_TEXT,
  error: ERROR_TEXT,
  signed_out: SIGNED_OUT_TEXT,
}
const noteOf = (answer: Fixed): Note =>
  answer.kind === 'not_set_up' ? NOT_SET_UP[answer.reason] : NOTES[answer.kind]

// After these replies the user can hand the question over.
const OFFERS_HANDOVER = new Set<Answer['kind']>([
  'handover',
  'error',
  'not_set_up',
])

function toAnswer(status: number, data: Answer | null): Answer {
  if (status === 401) return { kind: 'signed_out' }
  if (data?.kind === 'answer' && typeof data.text === 'string') return data
  if (data?.kind === 'not_set_up') {
    return data.reason in NOT_SET_UP ? data : { kind: 'error' }
  }
  if (data && data.kind in NOTES) return data
  // No reply of app.py: the proxy's rate limit, or the server is not reached.
  return { kind: status === 429 ? 'busy' : 'error' }
}

// A summary row without the browser's own triangle; ChevronIcon shows the state.
const SUMMARY =
  'flex min-h-11 cursor-pointer list-none items-center gap-2 [&::-webkit-details-marker]:hidden'

const KEY =
  'border-line bg-card rounded border px-1 py-px font-sans text-[0.6875rem]'

/**
 * A pack entry as the pack has it: its metadata line, then its text, one
 * paragraph per line. Set off from the answer, so it reads as the document
 * the answer was checked against.
 */
function Entry({ text }: { text: string }) {
  const [firstLine, ...rest] = text.split('\n')
  const meta = /^\*\*[^*]+:\*\*/.test(firstLine) ? firstLine : ''
  return (
    <div className="bg-paper mb-3 space-y-2.5 rounded-xl px-3.5 py-3 text-sm">
      {meta && (
        <p className="text-muted text-xs leading-relaxed break-words">
          <Inline text={meta} />
        </p>
      )}
      <RichText text={meta ? rest.join('\n') : text} eachLine />
    </div>
  )
}

/**
 * A source is the pack entry itself: a tap opens its text, so the user can
 * check the answer against it.
 */
function Sources({ sources }: { sources: Source[] }) {
  return (
    <div className="border-line mt-4 border-t pt-3">
      <p className="text-muted text-xs font-semibold tracking-wide uppercase">
        {SOURCES_LABEL}
      </p>
      <ul className="divide-line divide-y">
        {sources.map((source) => (
          <li key={source.id}>
            <details className="group">
              <summary className={`${SUMMARY} py-1.5`}>
                <span className="min-w-0 flex-1">
                  <span className="font-semibold">{source.title}</span>
                  {source.note && (
                    <span className="bg-note ml-2 inline-block rounded-md px-1.5 py-0.5 text-xs font-semibold whitespace-nowrap">
                      {source.note}
                    </span>
                  )}
                </span>
                <ChevronIcon className="text-muted shrink-0 transition-transform group-open:rotate-180 motion-reduce:transition-none" />
              </summary>
              <Entry text={source.text} />
            </details>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Reply({
  answer,
  question,
}: {
  answer: Answer | null
  question: string
}) {
  if (!answer) {
    return (
      <p className="text-muted flex items-center gap-3">
        <span aria-hidden className="flex gap-1">
          {['', '[animation-delay:200ms]', '[animation-delay:400ms]'].map(
            (delay) => (
              <span
                key={delay}
                className={`bg-brand size-2 animate-pulse rounded-full motion-reduce:animate-none ${delay}`}
              />
            ),
          )}
        </span>
        {WAITING_TEXT}
      </p>
    )
  }
  if (answer.kind !== 'answer') {
    // A fixed text, in the language of the question. The page itself is
    // English, so a German note says so for screen readers.
    const language = languageOf(question)
    return <p lang={language}>{noteOf(answer)[language]}</p>
  }
  return (
    <>
      <RichText text={answer.text} />
      <Sources sources={answer.sources} />
    </>
  )
}

/**
 * Thumbs up or down under a reply, once. app.py logs the rating with the
 * reply's sources and settings, never its text.
 */
function Rating({
  rated,
  onRate,
}: {
  rated: Turn['rated']
  onRate: (helpful: boolean) => void
}) {
  const saved = rated?.saved ?? null
  return (
    <div className="text-muted flex items-center gap-1 text-sm">
      <p role="status" className="mr-1">
        {saved === null ? RATING_LABEL : saved ? RATED_TEXT : NOT_RATED_TEXT}
      </p>
      {[true, false].map((helpful) => (
        <button
          key={String(helpful)}
          type="button"
          onClick={() => onRate(helpful)}
          disabled={rated !== undefined}
          aria-pressed={rated?.helpful === helpful}
          aria-label={helpful ? 'Helpful' : 'Not helpful'}
          title={helpful ? 'Helpful' : 'Not helpful'}
          className="enabled:hover:text-ink enabled:hover:bg-line/40 aria-pressed:text-brand grid size-9 place-items-center rounded-lg transition-colors disabled:cursor-default motion-reduce:transition-none"
        >
          <ThumbIcon down={!helpful} />
        </button>
      ))}
    </div>
  )
}

/** The first-use instructions, one tap away. */
function Help() {
  return (
    <details className="group border-line bg-note mt-8 rounded-xl border px-4">
      <summary className={`${SUMMARY} justify-between font-semibold`}>
        {HELP_TITLE}
        <ChevronIcon className="text-muted shrink-0 transition-transform group-open:rotate-180 motion-reduce:transition-none" />
      </summary>
      <div className="space-y-3 pb-4">
        <p>
          <strong>{INTRO_LEAD}</strong> {INTRO_TEXT}
        </p>
        <ol className="list-decimal space-y-1.5 pl-6">
          {INTRO_STEPS.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
      </div>
    </details>
  )
}

export function Ask({ ready, chats }: { ready: boolean; chats: Chats }) {
  const inputId = useId()
  const noticeId = useId()
  const [question, setQuestion] = useState('')
  const box = useRef<HTMLTextAreaElement>(null)
  const newest = useRef<HTMLElement>(null)
  const chat = chats.current
  const turns = chat?.turns ?? NO_TURNS
  const last = turns.at(-1)
  const waiting = last !== undefined && last.answer === null
  const answered = last?.answer != null

  // The box grows with the question, up to its largest height (max-h-40).
  useLayoutEffect(() => {
    const field = box.current
    if (!field) return
    field.style.height = 'auto'
    field.style.height = `${field.scrollHeight}px`
  }, [question])

  // On a computer the cursor is in the box on every view, so nobody has to
  // look for it. Not on a phone: there the keyboard would cover the examples.
  // A screen reader then starts at the box and reads its notice with it
  // (aria-describedby).
  useEffect(() => {
    if (window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      box.current?.focus({ preventScroll: true })
    }
  }, [chat?.id])

  // The home view starts at the top. In a chat, a new question, its answer
  // and the chat opened from the list start with the newest question; a
  // rating or a hand-over further up does not move the page.
  useEffect(() => {
    if (!turns.length) {
      window.scrollTo({ top: 0 })
      return
    }
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    newest.current?.scrollIntoView({
      block: 'start',
      behavior: calm ? 'auto' : 'smooth',
    })
  }, [chat?.id, turns.length, answered])

  const ask = async (text: string) => {
    const asked = text.trim()
    if (!asked || waiting) return
    const { id, key } = chats.add(asked)
    const { status, data } = await send<Answer>('ask', { question: asked })
    chats.update(id, key, { answer: toAnswer(status, data) })
  }

  const rate = async (
    id: number,
    key: number,
    reply: string,
    helpful: boolean,
  ) => {
    chats.update(id, key, { rated: { helpful, saved: null } })
    const { data } = await send<{ ok: boolean }>('feedback', { id: reply, helpful })
    chats.update(id, key, { rated: { helpful, saved: data?.ok === true } })
  }

  const askTyped = () => {
    if (!question.trim() || waiting) return
    void ask(question)
    setQuestion('')
    // On a phone the keyboard closes, so the answer has the screen.
    if (window.matchMedia('(pointer: coarse)').matches) box.current?.blur()
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    askTyped()
  }

  // Enter sends, Shift+Enter starts a new line.
  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key !== 'Enter' || event.shiftKey) return
    if (event.nativeEvent.isComposing) return
    event.preventDefault()
    askTyped()
  }

  // The home view: the welcome, the question box, then the examples, the
  // tab's chats and the help. A chat: its questions and replies, then the
  // box. On a phone the box is pinned to the bottom of the screen, where a
  // thumb reaches it. On a wide screen it would then sit far below the
  // welcome, so the home view shows it in place, under the welcome; in a
  // chat it is pinned to the bottom at every width. One box in one place of
  // the document: only the layout moves it, so it keeps its text and the
  // cursor.
  const home = chat === null

  return (
    <>
      <div
        className={`mx-auto w-full max-w-3xl px-4 pt-5 ${home ? '' : 'flex-1 pb-8'}`}
      >
        {!ready && (
          <p
            role="status"
            className="border-line bg-card mb-5 rounded-xl border p-3"
          >
            {NOT_SET_UP.key.en}
          </p>
        )}

        {chat === null ? (
          <div className="pt-2 sm:pt-8 md:pt-12">
            <h2 className="text-2xl font-bold tracking-tight text-balance sm:text-3xl md:text-4xl">
              {WELCOME_TITLE}
            </h2>
            <p className="text-muted mt-2 max-w-[62ch] text-pretty md:mt-3 md:text-lg">
              {WELCOME_TEXT}
            </p>
          </div>
        ) : (
          // A new region per chat, so opening one does not read it all out.
          <div key={chat.id} aria-live="polite" className="space-y-8">
            {turns.map((turn, i) => {
              const { answer } = turn
              return (
                <article
                  key={turn.key}
                  ref={i === turns.length - 1 ? newest : undefined}
                  className="scroll-mt-20 space-y-3"
                >
                  <h2 className="sr-only">Question {turn.key + 1}</h2>
                  <p className="bg-brand animate-rise ml-auto w-fit max-w-[88%] rounded-2xl rounded-br-md px-4 py-2 break-words whitespace-pre-wrap text-white motion-reduce:animate-none">
                    {turn.question}
                  </p>
                  {/* A new key when the answer is there, so it arrives like the question did. */}
                  <div
                    key={answer ? 'reply' : 'waiting'}
                    className="border-line bg-card animate-rise rounded-2xl rounded-bl-md border px-4 py-3 motion-reduce:animate-none sm:max-w-[92%]"
                  >
                    <Reply answer={answer} question={turn.question} />
                  </div>
                  {answer && 'id' in answer && (
                    <Rating
                      rated={turn.rated}
                      onRate={(helpful) =>
                        void rate(chat.id, turn.key, answer.id, helpful)
                      }
                    />
                  )}
                  {answer && OFFERS_HANDOVER.has(answer.kind) && (
                    <Handover
                      question={turn.question}
                      issue={turn.issue}
                      onDone={(issue) =>
                        chats.update(chat.id, turn.key, { issue })
                      }
                    />
                  )}
                </article>
              )
            })}
          </div>
        )}
      </div>

      <div
        className={`border-line bg-paper/95 sticky bottom-0 order-last border-t backdrop-blur ${
          home
            ? 'md:static md:order-none md:mt-6 md:border-t-0 md:bg-transparent md:backdrop-blur-none'
            : ''
        }`}
      >
        <form onSubmit={submit} className="mx-auto w-full max-w-3xl px-4 pt-3">
          {/* Field and button are one frame, and the frame shows the focus.
              The space inside the frame belongs to the field, so a click
              anywhere but on the button puts the cursor in it. */}
          <div className="border-edge bg-card shadow-lift has-[textarea:focus-visible]:border-focus has-[textarea:focus-visible]:ring-focus/25 flex items-end rounded-[1.75rem] border transition-[border-color,box-shadow] has-[textarea:focus-visible]:ring-4 motion-reduce:transition-none">
            <label htmlFor={inputId} className="sr-only">
              Your question
            </label>
            <textarea
              ref={box}
              id={inputId}
              rows={1}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={onKeyDown}
              maxLength={MAX_CHARS}
              placeholder="Type your question …"
              autoComplete="off"
              enterKeyHint="send"
              aria-describedby={noticeId}
              className={`placeholder:text-muted/80 max-h-40 min-h-14 min-w-0 flex-1 resize-none rounded-l-[1.75rem] bg-transparent py-4 pr-2 pl-4 outline-none ${
                home ? 'md:min-h-15 md:py-[1.125rem] md:pl-5' : ''
              }`}
            />
            <button
              type="submit"
              disabled={waiting || !question.trim()}
              aria-label="Ask"
              title="Ask"
              className={`bg-brand enabled:hover:bg-brand-dark disabled:bg-line/60 disabled:text-muted my-1.5 mr-1.5 grid size-11 shrink-0 place-items-center rounded-full text-white transition-colors motion-reduce:transition-none ${
                home ? 'md:my-2 md:mr-2' : ''
              }`}
            >
              {waiting ? (
                <BusyIcon className="animate-spin motion-reduce:animate-none" />
              ) : (
                <SendIcon />
              )}
            </button>
          </div>
        </form>
        <div
          className={`text-muted mx-auto flex w-full max-w-3xl items-baseline gap-4 px-4 pt-2 pb-[max(0.625rem,env(safe-area-inset-bottom))] text-xs ${
            home ? 'md:px-9 md:pb-0' : ''
          }`}
        >
          <p id={noticeId} className="mr-auto">
            {NOTICE}
          </p>
          {/* Only where there is a keyboard to press them on. */}
          <p className="hidden shrink-0 pointer-fine:md:block">
            <kbd className={KEY}>Enter</kbd> to send,{' '}
            <kbd className={KEY}>Shift</kbd> + <kbd className={KEY}>Enter</kbd>{' '}
            for a new line
          </p>
        </div>
      </div>

      {home && (
        <div className="mx-auto w-full max-w-3xl flex-1 px-4 pb-8">
          <div className="mt-6 md:mt-9">
            <p className="text-muted text-sm">{EXAMPLES_LABEL}</p>
            {/* A list on a phone; side by side where there is room. */}
            <ul className="mt-2 grid gap-2 md:auto-cols-fr md:grid-flow-col md:gap-3">
              {EXAMPLES.map((example) => (
                <li key={example}>
                  {/* One tap asks: no typing, and no keyboard over the answer. */}
                  <button
                    type="button"
                    onClick={() => void ask(example)}
                    className="group border-line bg-card hover:border-brand flex h-full min-h-11 w-full items-center gap-3 rounded-xl border px-4 py-2 text-left transition-[border-color,box-shadow] hover:shadow-sm motion-reduce:transition-none md:py-3"
                  >
                    <span className="min-w-0 flex-1">{example}</span>
                    <ArrowIcon className="text-brand shrink-0 transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none" />
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <ChatList chats={chats.chats} onOpen={chats.show} />
          <Help />
        </div>
      )}
    </>
  )
}
