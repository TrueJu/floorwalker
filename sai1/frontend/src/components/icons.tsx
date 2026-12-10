/** The page's few icons, drawn here so it loads nothing from outside. */
type Props = { className?: string }

const base = {
  width: 20,
  height: 20,
  viewBox: '0 0 20 20',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 2,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
} as const

/** The page's mark: an answer (the speech bubble) that was checked. */
export function Mark({ className }: Props) {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 28 28"
      aria-hidden
      className={className}
    >
      <rect width="28" height="28" rx="8" className="fill-brand" />
      <path
        d="M10 7.5h8a3 3 0 0 1 3 3v5a3 3 0 0 1-3 3h-3.6l-3.3 2.8a.6.6 0 0 1-1-.5v-2.4A3 3 0 0 1 7 15.5v-5a3 3 0 0 1 3-3Z"
        fill="#fff"
      />
      <path
        d="m11.2 13.1 2 2 3.7-3.9"
        fill="none"
        className="stroke-brand"
        strokeWidth="1.9"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export function SendIcon({ className }: Props) {
  return (
    <svg {...base} className={className}>
      <path d="M10 16V4M4.5 9.5 10 4l5.5 5.5" />
    </svg>
  )
}

/** Turns while an answer is on its way (the class does the turning). */
export function BusyIcon({ className }: Props) {
  return (
    <svg {...base} className={className}>
      <path d="M10 3a7 7 0 1 1-7 7" />
    </svg>
  )
}

export function ChevronIcon({ className }: Props) {
  return (
    <svg {...base} className={className}>
      <path d="m5 7.5 5 5 5-5" />
    </svg>
  )
}

export function PlusIcon({ className }: Props) {
  return (
    <svg {...base} className={className}>
      <path d="M10 4v12M4 10h12" />
    </svg>
  )
}

export function ArrowIcon({ className }: Props) {
  return (
    <svg {...base} className={className}>
      <path d="M4 10h12M11 5l5 5-5 5" />
    </svg>
  )
}

/** Thumbs up; `down` turns it over. */
export function ThumbIcon({
  className,
  down = false,
}: Props & { down?: boolean }) {
  return (
    <svg {...base} className={className}>
      <path
        d="M5.5 8.5H3.5a1 1 0 0 0-1 1v6.6a1 1 0 0 0 1 1h2M5.5 8.5 9 2.8a1.7 1.7 0 0 1 3.1 1.3l-.8 3.4h4.4a1.8 1.8 0 0 1 1.75 2.2l-1.4 6a1.8 1.8 0 0 1-1.75 1.4H5.5Z"
        transform={down ? 'rotate(180 10 10)' : undefined}
      />
    </svg>
  )
}
