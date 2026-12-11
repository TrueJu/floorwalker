import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { send } from './components/api'
import { Assistant } from './components/assistant'
import { Login } from './components/login'
import { NotFound } from './components/not-found'
import type { TeamState } from './components/team'
import './floorwalker.css'

// access: is there a sign-in (RAG_ACCESS_PASSWORD), and has this browser done it
type State = {
  ready: boolean
  team: TeamState
  access: 'off' | 'locked' | 'open'
}

const root = createRoot(document.getElementById('root')!)

function start() {
  // Without the state the page still opens, after 3 s at the latest; a
  // question then says what is wrong.
  const late = new Promise<{ data: null }>((done) =>
    setTimeout(() => done({ data: null }), 3000),
  )
  void Promise.race([send<State>('state'), late]).then(({ data }) => {
    root.render(
      <StrictMode>
        {data?.access === 'locked' ? (
          <Login onSignedIn={start} />
        ) : (
          <Assistant
            ready={data?.ready ?? true}
            team={data?.team ?? 'locked'}
          />
        )}
      </StrictMode>,
    )
  })
}

// app.py serves this page with status 404 for any address it does not know.
if (!['/', '/index.html'].includes(window.location.pathname)) {
  document.title = 'Page not found'
  root.render(<NotFound />)
} else {
  start()
}
