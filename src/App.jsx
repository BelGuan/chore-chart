import { useCallback, useEffect, useState } from 'react'
import { getBoard } from './api.js'
import ChoreDialog from './ChoreDialog.jsx'
import Magnet from './Magnet.jsx'
import PeopleDialog from './PeopleDialog.jsx'
import Today from './Today.jsx'
import WeekChart from './WeekChart.jsx'
import { weekdayOf } from './week.js'

export default function App() {
  const [board, setBoard] = useState(null)
  const [error, setError] = useState('')
  const [now, setNow] = useState(() => new Date())
  const [who, setWho] = useState(null) // null shows everyone
  const [editing, setEditing] = useState(null) // the chore open in the dialog
  const [showPeople, setShowPeople] = useState(false)

  const load = useCallback(async () => {
    const next = await getBoard()
    setBoard(next)
    setError('')
    setWho((w) => (next.people.some((p) => p.id === w) ? w : null))
  }, [])

  // Load now, and again whenever someone comes back to the page.
  useEffect(() => {
    const refresh = () => {
      if (document.hidden) return
      setNow(new Date())
      load().catch((e) => setError(e.message))
    }
    refresh()
    document.addEventListener('visibilitychange', refresh)
    return () => document.removeEventListener('visibilitychange', refresh)
  }, [load])

  if (!board) {
    return (
      <main className="fridge">
        <h1>Chore chart</h1>
        <p role="status">{error || 'Opening the chart…'}</p>
        {error && <button className="button" onClick={() => location.reload()}>Try again</button>}
      </main>
    )
  }

  const { people } = board
  const chores = who === null ? board.chores : board.chores.filter((c) => c.person_id === who)
  const newChore = { title: '', points: 10, days: [weekdayOf(now)], person_id: who ?? people[0].id }

  return (
    <main className="fridge">
      <header className="top">
        <h1>Chore chart</h1>
        <nav aria-label="Whose chores to show">
          <button aria-pressed={who === null} onClick={() => setWho(null)}>Everyone</button>
          {people.map((p) => (
            <button key={p.id} aria-pressed={who === p.id} onClick={() => setWho(p.id)}>
              <Magnet people={people} personId={p.id} size={16} />
              {p.name}
            </button>
          ))}
          <button className="edit" onClick={() => setShowPeople(true)}>Edit people</button>
        </nav>
      </header>
      {error && <p className="error" role="alert">{error}</p>}

      <div className="door">
        <Today
          now={now}
          people={people}
          chores={chores.filter((c) => c.days.includes(weekdayOf(now)))}
          onOpen={setEditing}
        />
        <WeekChart
          now={now}
          people={people}
          chores={chores}
          onOpen={setEditing}
          onAdd={() => setEditing(newChore)}
        />
      </div>

      {editing && (
        <ChoreDialog
          chore={editing}
          people={people}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            await load()
            setEditing(null)
          }}
        />
      )}
      {showPeople && (
        <PeopleDialog people={people} onClose={() => setShowPeople(false)} onSaved={load} />
      )}
    </main>
  )
}
