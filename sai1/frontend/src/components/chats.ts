import { useEffect, useRef, useState } from 'react'
import type { NOT_SET_UP } from '../content/ui'

export type Source = { id: string; title: string; note: string; text: string }
// `id` names the reply for its rating; app.py keeps no text with it.
export type Answer =
  | { kind: 'answer'; id: string; text: string; sources: Source[] }
  | { kind: 'handover' | 'out_of_scope'; id: string }
  | { kind: 'not_set_up'; reason: keyof typeof NOT_SET_UP }
  | { kind: 'busy' | 'error' | 'signed_out' }

export type Turn = {
  key: number
  question: string
  answer: Answer | null
  rated?: { helpful: boolean; saved: boolean | null }
  issue?: string
}
// `at`: when the last question was asked; the list is in that order.
export type Chat = { id: number; at: number; turns: Turn[] }

type Saved = { chats: Chat[]; open: number | null }

// Kept for the tab, like the team password: a reload keeps the chats,
// closing the tab forgets them.
const KEY = 'floorwalker-chats'
const KEEP = 20

function load(): Saved {
  try {
    const raw = sessionStorage.getItem(KEY)
    const saved = (raw ? JSON.parse(raw) : null) as Saved | null
    if (!saved || !Array.isArray(saved.chats)) return { chats: [], open: null }
    const chats = saved.chats
      .filter((chat) => typeof chat?.id === 'number' && chat.turns?.length > 0)
      // the request of a question still waiting is gone with the reload
      .map((chat) => ({
        ...chat,
        turns: chat.turns.map((turn) =>
          turn.answer ? turn : { ...turn, answer: { kind: 'error' as const } },
        ),
      }))
    const open = chats.some((chat) => chat.id === saved.open) ? saved.open : null
    return { chats, open }
  } catch {
    return { chats: [], open: null }
  }
}

function save(saved: Saved) {
  // Full storage: drop the oldest chats until it fits. Blocked storage:
  // the chats stay until the next reload.
  for (let keep = saved.chats.length; keep >= 0; keep--) {
    try {
      const chats = saved.chats.slice(0, keep)
      sessionStorage.setItem(KEY, JSON.stringify({ ...saved, chats }))
      return
    } catch {
      // try with one chat less
    }
  }
}

export function useChats() {
  const [{ chats, open }, setSaved] = useState(load)
  const lastId = useRef(0)
  const current = chats.find((chat) => chat.id === open) ?? null

  useEffect(() => save({ chats, open }), [chats, open])

  /** Adds the question to the open chat, or starts a new one. */
  const add = (question: string) => {
    lastId.current = Math.max(lastId.current, ...chats.map((chat) => chat.id))
    const id = current?.id ?? ++lastId.current
    const key = current?.turns.length ?? 0
    const turn: Turn = { key, question, answer: null }
    setSaved((now) => {
      const turns = now.chats.find((chat) => chat.id === id)?.turns ?? []
      const chat = { id, at: Date.now(), turns: [...turns, turn] }
      const others = now.chats.filter((other) => other.id !== id)
      return { open: id, chats: [chat, ...others].slice(0, KEEP) }
    })
    return { id, key }
  }

  const update = (id: number, key: number, change: Partial<Turn>) =>
    setSaved((now) => ({
      ...now,
      chats: now.chats.map((chat) =>
        chat.id !== id
          ? chat
          : {
              ...chat,
              turns: chat.turns.map((turn) =>
                turn.key === key ? { ...turn, ...change } : turn,
              ),
            },
      ),
    }))

  // null is the home view
  const show = (id: number | null) => setSaved((now) => ({ ...now, open: id }))

  return { chats, current, add, update, show }
}

export type Chats = ReturnType<typeof useChats>
