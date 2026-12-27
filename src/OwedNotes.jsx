import { useState } from 'react'
import { settlePurchase } from './api.js'
import Magnet from './Magnet.jsx'
import { useSave } from './useSave.js'

function OwedRow({ purchase, people, onSaved }) {
  const { busy, error, run } = useSave()
  const [sure, setSure] = useState(false)
  const settle = (result) =>
    run(async () => {
      await settlePurchase(purchase.id, result)
      await onSaved()
    })

  return (
    <li>
      <div className="line">
        <Magnet people={people} personId={purchase.buyer_id} />
        <span>
          {purchase.title}
          <small>For {people.find((p) => p.id === purchase.buyer_id)?.name ?? 'someone who left'}</small>
        </span>
      </div>
      <div className="settle">
        <button className="button" disabled={busy} onClick={() => settle('given')}>Given</button>
        <button
          className="quiet"
          disabled={busy}
          onClick={() => (sure ? settle('cancelled') : setSure(true))}
        >
          {sure ? `Yes, return ${purchase.cost} points` : "Can't do it"}
        </button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
    </li>
  )
}

export default function OwedNotes({ owed, people, me, onSaved }) {
  const iOwe = owed.filter((p) => p.giver_id === me.id)
  const coming = owed.filter((p) => p.buyer_id === me.id)

  return (
    <>
      {iOwe.length > 0 && (
        <section className="paper note action" aria-label="You owe">
          <h2>You owe</h2>
          <ul>
            {iOwe.map((p) => (
              <OwedRow key={p.id} purchase={p} people={people} onSaved={onSaved} />
            ))}
          </ul>
        </section>
      )}
      {coming.length > 0 && (
        <section className="paper note coming" aria-label="Coming to you">
          <h2>Coming to you</h2>
          <ul>
            {coming.map((p) => (
              <li key={p.id} className="line">
                <Magnet people={people} personId={p.giver_id} />
                <span>
                  {p.title}
                  <small>From {people.find((x) => x.id === p.giver_id)?.name}</small>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  )
}
