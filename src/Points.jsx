import { useEffect, useState } from 'react'
import { getHistory } from './api.js'
import Dialog from './Dialog.jsx'
import Magnet from './Magnet.jsx'

export function Points({ people, balances, onHistory }) {
  return (
    <section className="paper points" aria-labelledby="points">
      <h2 id="points">Points</h2>
      <ul>
        {people.map((p) => (
          <li key={p.id}>
            <Magnet people={people} personId={p.id} />
            <span>{p.name}</span>
            <b>{balances[p.id] ?? 0}</b>
          </li>
        ))}
      </ul>
      <button className="quiet" onClick={onHistory}>See history</button>
    </section>
  )
}

export function HistoryDialog({ people, onClose }) {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    getHistory().then(setRows).catch((e) => setError(e.message))
  }, [])
  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'someone who left'

  return (
    <Dialog title="Points history" onClose={onClose}>
      {error && <p className="error" role="alert">{error}</p>}
      {rows?.length === 0 && <p>No points yet. They show up here once a chore is approved.</p>}
      <ul className="history">
        {rows?.map((r) => (
          <li key={`${r.kind}-${r.id}`}>
            <Magnet people={people} personId={r.person_id} />
            <span>
              {r.title}
              <small>
                {nameOf(r.person_id)},{' '}
                {new Date(r.when).toLocaleDateString('en-CA', { month: 'short', day: 'numeric' })}.{' '}
                {r.kind === 'chore' ? 'Approved by' : 'From'} {nameOf(r.other_id)}.
              </small>
            </span>
            <b>{r.points > 0 ? `+${r.points}` : `\u2212${-r.points}`}</b>
          </li>
        ))}
      </ul>
    </Dialog>
  )
}
