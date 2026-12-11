import { toBlocks } from '../lib/blocks'

/** The model and the pack mark words with **; everything else is shown as written. */
export function Inline({ text }: { text: string }) {
  const parts = text.split(/\*\*(.+?)\*\*/g)
  return (
    <>
      {parts.map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part))}
    </>
  )
}

/**
 * An answer or a pack entry: paragraphs, numbered steps and bullet points.
 * `eachLine` is for a pack entry, where every line is a paragraph.
 */
export function RichText({
  text,
  eachLine = false,
}: {
  text: string
  eachLine?: boolean
}) {
  return (
    <div className="space-y-3 break-words">
      {toBlocks(text, eachLine).map((block, i) =>
        block.kind === 'steps' ? (
          <ol key={i} className="list-decimal space-y-1.5 pl-6">
            {block.items.map((item, j) => (
              // The number the model wrote, also when a list starts above 1.
              <li key={j} value={item.number} className="whitespace-pre-wrap">
                <Inline text={item.text} />
              </li>
            ))}
          </ol>
        ) : block.kind === 'points' ? (
          <ul key={i} className="list-disc space-y-1.5 pl-6">
            {block.items.map((item, j) => (
              <li key={j} className="whitespace-pre-wrap">
                <Inline text={item} />
              </li>
            ))}
          </ul>
        ) : (
          <p key={i} className="whitespace-pre-wrap">
            <Inline text={block.text} />
          </p>
        ),
      )}
    </div>
  )
}
