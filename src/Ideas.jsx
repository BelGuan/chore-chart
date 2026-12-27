import { useState } from 'react'
import { addStarterIdeas, deleteAllIdeas, offerIdeas } from './api.js'
import { useSave } from './useSave.js'

// Suggested rewards nobody has promised yet. Offering one makes it a real reward from you.
export default function Ideas({ ideas, onAdd, onEdit, onSaved }) {
  const { busy, error, run } = useSave()
  const [sure, setSure] = useState('') // "offer" or "delete", after the first tap

  async function save(action) {
    setSure('')
    const worked = await run(async () => {
      await action()
      await onSaved()
    })
    if (!worked) onSaved().catch(() => {}) // show what changed
  }
  const confirm = (what, action) => () => (sure === what ? save(action) : setSure(what))

  return (
    <details className="ideas">
      <summary>Need ideas? ({ideas.length})</summary>
      <header>
          <p>
            {ideas.length > 0
              ? 'Nobody has promised these yet. Offer one and it becomes a reward from you.'
              : 'The list is empty. Add your own, or bring back the starter ideas.'}
          </p>
        <button className="quiet" onClick={onAdd}>Add an idea</button>
      </header>
      {error && <p className="error" role="alert">{error}</p>}
      <ul>
        {ideas.map((idea) => (
          <li key={idea.id}>
            <span>
              {idea.title}
              <small>{idea.cost} points</small>
            </span>
            <button className="quiet" aria-label={`Edit ${idea.title}`} onClick={() => onEdit(idea)}>
              Edit
            </button>
            <button
              className="offer"
              disabled={busy}
              aria-label={`Offer ${idea.title}`}
              onClick={() => save(() => offerIdeas([idea]))}
            >
              Offer
            </button>
          </li>
        ))}
      </ul>
      <div className="all">
        {ideas.length > 1 && (
          <button className="quiet" disabled={busy} onClick={confirm('offer', () => offerIdeas(ideas))}>
            {sure === 'offer' ? `Yes, I promise all ${ideas.length}` : 'Offer all'}
          </button>
        )}
        {ideas.length > 0 ? (
          <button className="quiet danger" disabled={busy} onClick={confirm('delete', deleteAllIdeas)}>
            {sure === 'delete' ? 'Yes, delete all ideas' : 'Delete all ideas'}
          </button>
        ) : (
          <button className="quiet" disabled={busy} onClick={() => save(addStarterIdeas)}>
            Bring back starter ideas
          </button>
        )}
      </div>
    </details>
  )
}
