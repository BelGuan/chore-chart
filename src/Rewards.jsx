import { useState } from 'react'
import { deleteMyRewards, redeemReward } from './api.js'
import Ideas from './Ideas.jsx'
import Magnet from './Magnet.jsx'
import { useSave } from './useSave.js'

function Coupon({ reward, people, balance, onSaved }) {
  const { busy, error, run } = useSave()
  const [sure, setSure] = useState(false)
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
        From {people.find((p) => p.id === reward.person_id)?.name}
      </p>
      <b className="cost">{reward.cost} points</b>
      {short > 0 && <p className="short">{short} more to go</p>}
      {short <= 0 && !sure && (
        <button className="button" onClick={() => setSure(true)}>Redeem</button>
      )}
      {short <= 0 && sure && (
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
  const others = rewards.filter((r) => r.person_id !== me.id)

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
          <h2 id="rewards">Spend your points</h2>
          <p>You have {balance} points.</p>
        </div>
      </header>
      {others.length === 0 ? (
        <p>Nobody is offering a reward yet. Ask someone to open this screen and offer one.</p>
      ) : (
        <ul>
          {others.map((r) => (
            <Coupon
              key={r.id}
              reward={r}
              people={people}
              balance={balance}
              onSaved={onSaved}
            />
          ))}
        </ul>
      )}
      <h2 className="second">Rewards you give</h2>
      <p>Other people can spend their points on these. You then owe it to them.</p>
      {mine.length > 0 && (
        <ul className="mine">
          {mine.map((r) => (
            <li key={r.id}>
              <span>
                {r.title}
                <small>{r.cost} points</small>
              </span>
              <button className="quiet" aria-label={`Edit ${r.title}`} onClick={() => onOpen('reward', r)}>
                Edit
              </button>
            </li>
          ))}
        </ul>
      )}
      <button className="button" onClick={() => onOpen('reward', { title: '', cost: 100 })}>
        Offer a reward
      </button>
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
