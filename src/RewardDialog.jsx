import { useState } from 'react'
import { deleteReward, saveReward } from './api.js'
import Dialog from './Dialog.jsx'
import { useSave } from './useSave.js'

export default function RewardDialog({ reward, onClose, onSaved }) {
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
    <Dialog title={reward.id ? 'Edit reward' : 'Offer a reward'} onClose={onClose}>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          save(() => saveReward({ id: reward.id, title, cost: Number(cost) }))
        }}
      >
        <label>
          What you will do or give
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
          <button className="button" disabled={busy}>Save reward</button>
          {reward.id && (
            <button
              type="button"
              className="quiet danger"
              disabled={busy}
              onClick={() => (sure ? save(() => deleteReward(reward.id)) : setSure(true))}
            >
              {sure ? 'Yes, delete it' : 'Delete reward'}
            </button>
          )}
        </footer>
      </form>
    </Dialog>
  )
}
