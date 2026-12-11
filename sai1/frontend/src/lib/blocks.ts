/**
 * Splits an answer or a pack entry into paragraphs and lists, so numbered
 * steps are shown as a list with hanging lines instead of one run of text.
 * Nothing is read as HTML: the page shows every piece as plain text.
 */
export type Block =
  | { kind: 'text'; text: string }
  | { kind: 'steps'; items: { number: number; text: string }[] }
  | { kind: 'points'; items: string[] }

const STEP = /^\s*(\d{1,2})[.)]\s+(.+)$/
const POINT = /^\s*[-*•]\s+(.+)$/

/**
 * `eachLine`: every line that is not a list item is a paragraph of its own.
 * That is how the pack writes an entry; the model separates its paragraphs
 * with an empty line instead.
 */
export function toBlocks(text: string, eachLine = false): Block[] {
  const blocks: Block[] = []
  let open: Block | null = null
  const start = (block: Block) => {
    blocks.push(block)
    open = block
    return block
  }

  for (const line of text.split('\n')) {
    if (!line.trim()) {
      open = null
      continue
    }
    const current = open as Block | null
    const step = line.match(STEP)
    const point = step ? null : line.match(POINT)
    if (step) {
      const list =
        current?.kind === 'steps'
          ? current
          : (start({ kind: 'steps', items: [] }) as Extract<
              Block,
              { kind: 'steps' }
            >)
      list.items.push({ number: Number(step[1]), text: step[2].trim() })
    } else if (point) {
      const list =
        current?.kind === 'points'
          ? current
          : (start({ kind: 'points', items: [] }) as Extract<
              Block,
              { kind: 'points' }
            >)
      list.items.push(point[1].trim())
    } else if (current?.kind === 'text') {
      if (eachLine) start({ kind: 'text', text: line })
      else current.text += `\n${line}`
    } else if (current && /^\s{2,}\S/.test(line)) {
      // An indented line continues the list item above it.
      if (current.kind === 'steps') {
        current.items[current.items.length - 1].text += `\n${line.trim()}`
      } else {
        current.items[current.items.length - 1] += `\n${line.trim()}`
      }
    } else {
      start({ kind: 'text', text: line })
    }
  }
  return blocks
}
