import { useCallback, useEffect, useState } from 'react'
import { getBoard, signOut } from './api.js'
import ChoreDialog from './ChoreDialog.jsx'
import MyChores from './MyChores.jsx'
import PeopleDialog from './PeopleDialog.jsx'
import { HistoryDialog, Points } from './Points.jsx'
import ProofDialog from './ProofDialog.jsx'
import RewardDialog from './RewardDialog.jsx'
import Rewards from './Rewards.jsx'
import SignIn from './SignIn.jsx'
import WeekChart from './WeekChart.jsx'
import { addDays, isoDay, weekdayOf, weekOf } from './week.js'

const SCREENS = [
  ['mine', 'My chores'],
  ['week', 'This week'],
  ['rewards', 'Rewards'],
]

export default function App() {
  const [board, setBoard] = useState(null)
  const [error, setError] = useState('')
  const [signedOut, setSignedOut] = useState(false)
  const [now, setNow] = useState(() => new Date())
  const [screen, setScreen] = useState('mine')
  const [open, setOpen] = useState(null) // the window on top: { name, ...what it needs }
  const close = () => setOpen(null)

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

  const { people, proofs } = board
  const me = people.find((p) => p.id === board.me)
  const balance = board.balances[me.id] ?? 0
  const today = isoDay(now)
  const proofFor = (chore, day) => proofs.find((p) => p.chore_id === chore.id && p.day === day)

  // Big chores stay open for 6 days after the day they were due. The backend checks this too.
  const isLate = (chore, day) =>
    ['biweekly', 'monthly'].includes(chore.repeat) && day < today && day >= isoDay(addDays(now, -6))

  async function leave() {
    try {
      await signOut()
      setScreen('mine')
      await load()
    } catch (e) {
      setError(e.message)
    }
  }

  function goTo(name) {
    setScreen(name)
    window.scrollTo(0, 0)
  }

  return (
    <main className="fridge">
      <header className="top">
        <h1>Chore chart</h1>
        <p>
          {me.name}
          <button className="quiet" onClick={() => setOpen({ name: 'people' })}>People</button>
          <button className="quiet" onClick={leave}>Sign out</button>
        </p>
      </header>
      <nav aria-label="Screens">
        {SCREENS.map(([name, label]) => (
          <button
            key={name}
            aria-current={screen === name ? 'page' : undefined}
            onClick={() => goTo(name)}
          >
            {label}
          </button>
        ))}
      </nav>
      {error && <p className="error" role="alert">{error}</p>}

      {screen === 'mine' && (
        <MyChores
          now={now}
          board={board}
          me={me}
          balance={balance}
          proofFor={proofFor}
          isLate={isLate}
          onOpenChore={(chore, day) => setOpen({ name: 'proof', chore, day })}
          // A proof keeps its own title and points, in case its chore was edited or deleted.
          onOpenProof={(p) =>
            setOpen({
              name: 'proof',
              chore: { id: p.chore_id, title: p.title, points: p.points },
              day: p.day,
              id: p.id,
            })
          }
          onSeeWeek={() => goTo('week')}
          onSaved={load}
        />
      )}
      {screen === 'week' && (
        <WeekChart
          now={now}
          people={people}
          me={me}
          chores={board.chores}
          proofFor={proofFor}
          onEdit={(chore) => setOpen({ name: 'chore', chore })}
          onAdd={(person_id) =>
            setOpen({
              name: 'chore',
              chore: { title: '', points: 10, repeat: 'weekly', days: [weekdayOf(now)], person_id },
            })
          }
          onOpenProof={(chore, day) => setOpen({ name: 'proof', chore, day })}
        />
      )}
      {screen === 'rewards' && (
        <>
          <Rewards
            rewards={board.rewards}
            ideas={board.ideas}
            people={people}
            me={me}
            balance={balance}
            onOpen={(kind, reward) => setOpen({ name: 'reward', kind, reward })}
            onSaved={load}
          />
          <Points
            people={people}
            balances={board.balances}
            onHistory={() => setOpen({ name: 'history' })}
          />
        </>
      )}

      {open?.name === 'chore' && (
        <ChoreDialog
          chore={open.chore}
          people={people}
          me={me}
          onClose={close}
          onSaved={async () => {
            await load()
            close()
          }}
        />
      )}
      {open?.name === 'proof' && (
        <ProofDialog
          chore={open.chore}
          day={open.day}
          proof={open.id ? proofs.find((p) => p.id === open.id) : proofFor(open.chore, open.day)}
          me={me}
          people={people}
          canStart={open.day === today || isLate(open.chore, open.day)}
          onClose={close}
          onSaved={load}
        />
      )}
      {open?.name === 'reward' && (
        <RewardDialog kind={open.kind} reward={open.reward} onClose={close} onSaved={load} />
      )}
      {open?.name === 'history' && <HistoryDialog people={people} onClose={close} />}
      {open?.name === 'people' && (
        <PeopleDialog people={people} me={me} onClose={close} onSaved={load} />
      )}
    </main>
  )
}
