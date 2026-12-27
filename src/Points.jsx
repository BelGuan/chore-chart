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
  const [proofs, setProofs] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    getHistory().then(setProofs).catch((e) => setError(e.message))
  }, [])
  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'someone who left'

  return (
    <Dialog title="Points history" onClose={onClose}>
      {error && <p className="error" role="alert">{error}</p>}
      {proofs?.length === 0 && <p>No points yet. They show up here once a chore is approved.</p>}
      <ul className="history">
        {proofs?.map((p) => (
          <li key={p.id}>
            <Magnet people={people} personId={p.person_id} />
            <span>
              {p.title}
              <small>
                {nameOf(p.person_id)}, {p.day}. Approved by {nameOf(p.decided_by_id)}.
              </small>
            </span>
            <b>+{p.points}</b>
          </li>
        ))}
      </ul>
    </Dialog>
  )
}
