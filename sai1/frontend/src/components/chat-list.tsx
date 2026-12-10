import { useId } from 'react'
import { CHATS_LABEL } from '../content/ui'
import type { Chat } from './chats'
import { ArrowIcon } from './icons'

const time = new Intl.DateTimeFormat('en-GB', {
  hour: '2-digit',
  minute: '2-digit',
})

function status(chat: Chat) {
  if (chat.turns.at(-1)?.answer === null) return 'Answering …'
  const count = chat.turns.length
  return count === 1 ? '1 question' : `${count} questions`
}

/** The tab's chats on the home view, each named by its first question. */
export function ChatList({
  chats,
  onOpen,
}: {
  chats: Chat[]
  onOpen: (id: number) => void
}) {
  const labelId = useId()
  if (!chats.length) return null
  return (
    <section aria-labelledby={labelId} className="mt-8">
      <h3 id={labelId} className="text-muted text-sm">
        {CHATS_LABEL}
      </h3>
      <ul className="mt-2 grid gap-2">
        {chats.map((chat) => (
          <li key={chat.id}>
            <button
              type="button"
              onClick={() => onOpen(chat.id)}
              className="group border-line bg-card hover:border-brand flex min-h-11 w-full items-center gap-3 rounded-xl border px-4 py-2.5 text-left transition-[border-color,box-shadow] hover:shadow-sm motion-reduce:transition-none"
            >
              <span className="min-w-0 flex-1">
                <span className="line-clamp-2 break-words">
                  {chat.turns[0].question}
                </span>
                <span className="text-muted mt-0.5 block text-sm">
                  {status(chat)} · {time.format(chat.at)}
                </span>
              </span>
              <ArrowIcon className="text-brand shrink-0 transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
