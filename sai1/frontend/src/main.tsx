import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { send } from './components/api'
import { Assistant } from './components/assistant'
import { NotFound } from './components/not-found'
import type { TeamState } from './components/team'
import './floorwalker.css'

type State = { ready: boolean; team: TeamState }

const root = createRoot(document.getElementById('root')!)

// app.py serves this page with status 404 for any address it does not know.
if (!['/', '/index.html'].includes(window.location.pathname)) {
  document.title = 'Page not found'
  root.render(<NotFound />)
} else {
  // Without the state the page still opens, after 3 s at the latest; a
  // question then says what is wrong.
  const late = new Promise<{ data: null }>((done) =>
    setTimeout(() => done({ data: null }), 3000),
  )
  void Promise.race([send<State>('state'), late]).then(({ data }) => {
    root.render(
      <StrictMode>
        <Assistant ready={data?.ready ?? true} team={data?.team ?? 'locked'} />
      </StrictMode>,
    )
  })
}
