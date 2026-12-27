import { useState } from 'react'
import { deleteIdea, deleteReward, saveIdea, saveReward } from './api.js'
import Dialog from './Dialog.jsx'
import { useSave } from './useSave.js'

const WORDS = {
  reward: { add: 'Offer a reward', what: 'What you will do or give', save: saveReward, remove: deleteReward },
  idea: { add: 'Add an idea', what: 'What would be a good prize', save: saveIdea, remove: deleteIdea },
}

// kind is "reward" (yours to give) or "idea" (nobody's yet).
export default function RewardDialog({ kind, reward, onClose, onSaved }) {
  const words = WORDS[kind]
  const [title, setTitle] = useState(reward.title)
  const [cost, setCost] = useState(reward.cost)
  const [sure, setSure] = useState(false)
  const { busy, error, run } = useSave()

  async function save(action) {
    const worked = await run(async () => {
      await action()
      await onSaved()
    })
    if (worked) onClose()
  }

  return (
    <Dialog title={reward.id ? `Edit ${kind}` : words.add} onClose={onClose}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          save(() => words.save({ id: reward.id, title, cost: Number(cost) }))
        }}
      >
        <label>
          {words.what}
          <input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={80} required />
        </label>
        <label>
          Price in points
          <input
            type="number"
            min="1"
            max="10000"
            value={cost}
            onChange={(e) => setCost(e.target.value)}
            required
          />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <footer>
          <button className="button" disabled={busy}>Save {kind}</button>
          {reward.id && (
            <button
              type="button"
              className="quiet danger"
              disabled={busy}
              onClick={() => (sure ? save(() => words.remove(reward.id)) : setSure(true))}
            >
              {sure ? 'Yes, delete it' : `Delete ${kind}`}
            </button>
          )}
        </footer>
      </form>
    </Dialog>
  )
}
