import { useState } from 'react'
import { deleteMyRewards, redeemReward } from './api.js'
import Ideas from './Ideas.jsx'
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

// onOpen(kind, item) opens the add or edit window for a "reward" or an "idea".
export default function Rewards({ rewards, ideas, people, me, balance, onOpen, onSaved }) {
  const { busy, error, run } = useSave()
  const [sure, setSure] = useState(false)
  const mine = rewards.filter((r) => r.person_id === me.id)

  function clearMine() {
    if (!sure) return setSure(true)
    setSure(false)
    run(async () => {
      await deleteMyRewards()
      await onSaved()
    })
  }

  return (
    <section className="paper rewards" aria-labelledby="rewards">
      <header>
        <div>
          <h2 id="rewards">Rewards</h2>
          <p>You have {balance} points.</p>
        </div>
        <button className="button" onClick={() => onOpen('reward', { title: '', cost: 100 })}>Offer a reward</button>
      </header>
      {rewards.length === 0 ? (
        <p>No rewards yet. Offer one of the ideas below, or make your own.</p>
      ) : (
        <ul>
          {rewards.map((r) => (
            <Coupon
              key={r.id}
              reward={r}
              people={people}
              me={me}
              balance={balance}
              onEdit={(r) => onOpen('reward', r)}
              onSaved={onSaved}
            />
          ))}
        </ul>
      )}
      {mine.length > 1 && (
        <button className="quiet danger" disabled={busy} onClick={clearMine}>
          {sure ? `Yes, delete my ${mine.length} rewards` : 'Delete all my rewards'}
        </button>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      <Ideas
        ideas={ideas}
        onAdd={() => onOpen('idea', { title: '', cost: 100 })}
        onEdit={(idea) => onOpen('idea', idea)}
        onSaved={onSaved}
      />
    </section>
  )
}
