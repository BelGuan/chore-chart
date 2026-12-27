import { useState } from 'react'
import { redeemReward } from './api.js'
import Magnet from './Magnet.jsx'
import { useSave } from './useSave.js'

function Coupon({ reward, people, me, balance, onEdit, onSaved }) {
  const { busy, error, run } = useSave()
  const [sure, setSure] = useState(false)
  const mine = reward.person_id === me.id
  const short = reward.cost - balance

  async function redeem() {
    const worked = await run(async () => {
      await redeemReward(reward)
      await onSaved()
    })
    setSure(false)
    if (!worked) onSaved().catch(() => {}) // the price or balance may have changed
  }

  return (
    <li className="coupon">
      <h3>{reward.title}</h3>
      <p>
        <Magnet people={people} personId={reward.person_id} size={14} />{' '}
        {mine ? 'You offer this' : `From ${people.find((p) => p.id === reward.person_id)?.name}`}
      </p>
      <b className="cost">{reward.cost} points</b>
      {mine && <button className="quiet" onClick={() => onEdit(reward)}>Edit</button>}
      {!mine && short > 0 && <p className="short">{short} more to go</p>}
      {!mine && short <= 0 && !sure && (
        <button className="button" onClick={() => setSure(true)}>Redeem</button>
      )}
      {!mine && short <= 0 && sure && (
        <div className="sure">
          <button className="button" disabled={busy} onClick={redeem}>
            Spend {reward.cost}
          </button>
          <button className="quiet" disabled={busy} onClick={() => setSure(false)}>
            Not yet
          </button>
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </li>
  )
}

export default function Rewards({ rewards, people, me, balance, onAdd, onEdit, onSaved }) {
  return (
    <section className="paper rewards" aria-labelledby="rewards">
      <header>
        <div>
          <h2 id="rewards">Rewards</h2>
          <p>You have {balance} points.</p>
        </div>
        <button className="button" onClick={onAdd}>Offer a reward</button>
      </header>
      {rewards.length === 0 ? (
        <p>No rewards yet. Offer something, like buying a meal, and set its price in points.</p>
      ) : (
        <ul>
          {rewards.map((r) => (
            <Coupon
              key={r.id}
              reward={r}
              people={people}
              me={me}
              balance={balance}
              onEdit={onEdit}
              onSaved={onSaved}
            />
          ))}
        </ul>
      )}
    </section>
  )
}
