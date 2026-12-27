import { useCallback, useEffect, useState } from 'react'
import { getBoard, signOut } from './api.js'
import ChoreDialog from './ChoreDialog.jsx'
import Magnet from './Magnet.jsx'
import OwedNotes from './OwedNotes.jsx'
import PeopleDialog from './PeopleDialog.jsx'
import { HistoryDialog, Points } from './Points.jsx'
import ProofDialog from './ProofDialog.jsx'
import ProofNote from './ProofNote.jsx'
import RewardDialog from './RewardDialog.jsx'
import Rewards from './Rewards.jsx'
import SignIn from './SignIn.jsx'
import Today from './Today.jsx'
import WeekChart from './WeekChart.jsx'
import { isoDay, weekdayOf, weekOf } from './week.js'

export default function App() {
  const [board, setBoard] = useState(null)
  const [error, setError] = useState('')
  const [now, setNow] = useState(() => new Date())
  const [who, setWho] = useState(null) // null shows everyone
  const [editing, setEditing] = useState(null) // the chore open in the dialog
  const [proving, setProving] = useState(null) // { chore, day, id } open in the photo dialog
  const [pricing, setPricing] = useState(null) // { kind, reward } open in the reward dialog
  const [showHistory, setShowHistory] = useState(false)
  const [signedOut, setSignedOut] = useState(false)
  const [showPeople, setShowPeople] = useState(false)

  const load = useCallback(async () => {
    let next
    try {
      next = await getBoard(isoDay(weekOf(new Date())[0]))
    } catch (e) {
      if (e.status !== 401) throw e
      setBoard(null)
      setSignedOut(true)
      return
    }
    setBoard(next)
    setSignedOut(false)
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

  if (signedOut) return <SignIn onSignedIn={load} />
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
  const me = people.find((p) => p.id === board.me)
  const toCheck = me.is_admin
    ? board.proofs.filter((p) => p.status === 'waiting' && p.person_id !== me.id)
    : []
  const sentBack = board.proofs.filter(
    (p) => p.status === 'returned' && p.person_id === me.id && p.chore_id !== null,
  )
  const chores = who === null ? board.chores : board.chores.filter((c) => c.person_id === who)
  const today = isoDay(now)
  const proofFor = (chore, day) =>
    board.proofs.find((p) => p.chore_id === chore.id && p.day === day)
  // A proof keeps its own title and points, in case its chore was edited or deleted.
  const openProof = (p) =>
    setProving({ chore: { id: p.chore_id, title: p.title, points: p.points }, day: p.day, id: p.id })
  async function leave() {
    try {
      await signOut()
      await load()
    } catch (e) {
      setError(e.message)
    }
  }
  const newChore = { title: '', points: 10, days: [weekdayOf(now)], person_id: me.is_admin ? (who ?? me.id) : me.id }
  // The backend checks this too. Here it only decides which chores look tappable.
  const canChange = (c) =>
    me.is_admin || (c.person_id === me.id && [null, me.id].includes(c.added_by_id))

  return (
    <main className="fridge">
      <header className="top">
        <div>
          <h1>Chore chart</h1>
          <p>
            Signed in as {me.name}{me.is_admin && ', admin'}. <button className="quiet" onClick={leave}>Sign out</button>
          </p>
        </div>
        <nav aria-label="Whose chores to show">
          <button aria-pressed={who === null} onClick={() => setWho(null)}>Everyone</button>
          {people.map((p) => (
            <button key={p.id} aria-pressed={who === p.id} onClick={() => setWho(p.id)}>
              <Magnet people={people} personId={p.id} size={16} />
              {p.name}
            </button>
          ))}
          <button className="edit" onClick={() => setShowPeople(true)}>{me.is_admin ? 'Edit people' : 'People'}</button>
        </nav>
      </header>
      {error && <p className="error" role="alert">{error}</p>}

      <div className="door">
        <div className="notes">
          <ProofNote title="To check" proofs={toCheck} people={people} onOpen={openProof} />
          <ProofNote title="Sent back" proofs={sentBack} people={people} onOpen={openProof} />
          <OwedNotes owed={board.owed} people={people} me={me} onSaved={load} />
          <Today
            now={now}
            people={people}
            chores={chores.filter((c) => c.days.includes(weekdayOf(now)))}
            proofOf={(c) => proofFor(c, today)}
            onOpen={(chore) => setProving({ chore, day: today })}
          />
          <Points
            people={people}
            balances={board.balances}
            onHistory={() => setShowHistory(true)}
          />
        </div>
        <div className="sheets">
          <WeekChart
            now={now}
            people={people}
            chores={chores}
            proofFor={proofFor}
            canChange={canChange}
            onOpen={setEditing}
            onOpenProof={(chore, day) => setProving({ chore, day })}
            onAdd={() => setEditing(newChore)}
          />
          <Rewards
            rewards={board.rewards}
            ideas={board.ideas}
            people={people}
            me={me}
            balance={board.balances[me.id] ?? 0}
            onOpen={(kind, reward) => setPricing({ kind, reward })}
            onSaved={load}
          />
        </div>
      </div>

      {editing && (
        <ChoreDialog
          chore={editing}
          people={people}
          me={me}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            await load()
            setEditing(null)
          }}
        />
      )}
      {proving && (
        <ProofDialog
          {...proving}
          proof={
            proving.id
              ? board.proofs.find((p) => p.id === proving.id)
              : proofFor(proving.chore, proving.day)
          }
          me={me}
          people={people}
          isToday={proving.day === today}
          onClose={() => setProving(null)}
          onSaved={load}
        />
      )}
      {pricing && (
        <RewardDialog {...pricing} onClose={() => setPricing(null)} onSaved={load} />
      )}
      {showHistory && <HistoryDialog people={people} onClose={() => setShowHistory(false)} />}
      {showPeople && (
        <PeopleDialog people={people} me={me} onClose={() => setShowPeople(false)} onSaved={load} />
      )}
    </main>
  )
}
