import { useState } from 'react'
import { approveProof, photoUrl, sendBack, sendProof, uploadPhoto } from './api.js'
import Dialog from './Dialog.jsx'
import { shrink } from './shrink.js'

const SLOTS = [
  { slot: 'before', label: 'Before', add: 'Add the before photo' },
  { slot: 'after', label: 'After', add: 'Add the after photo' },
]

// One window for three jobs: adding photos, checking someone else's, or just looking.
export default function ProofDialog({ chore, day, proof, people, me, isToday, onClose, onSaved }) {
  const [busy, setBusy] = useState('') // what is being saved: a slot name, or "form"
  const [error, setError] = useState('')
  const [note, setNote] = useState(null) // text once "Send back" is tapped

  const status = proof?.status ?? 'started'
  const mine = proof?.person_id === me.id
  const canAdd = status === 'started' ? isToday : status === 'returned' && mine
  const canCheck = status === 'waiting' && me.is_approver && !mine
  const ready = proof?.before && proof.after
  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'Someone'

  async function run(what, action, closeAfter = false) {
    setBusy(what)
    setError('')
    try {
      await action()
      await onSaved()
      if (closeAfter) return onClose()
    } catch (e) {
      setError(e.message)
    }
    setBusy('')
  }

  function pick(slot, input) {
    const file = input.files[0]
    input.value = '' // lets the same photo be picked again after an error
    if (file) run(slot, async () => uploadPhoto(chore.id, day, slot, await shrink(file)))
  }

  function submit(e) {
    e.preventDefault()
    if (canAdd) run('form', () => sendProof(chore.id, day))
    else if (note !== null) run('form', () => sendBack(proof.id, note), true)
    else run('form', () => approveProof(proof.id), true)
  }

  function message() {
    if (status === 'returned')
      return canAdd
        ? 'Change a photo if you need to, then send it in again.'
        : `Sent back to ${nameOf(proof.person_id)}.`
    if (status === 'waiting')
      return canCheck
        ? `${nameOf(proof.person_id)} did this for ${proof.points} points.`
        : `${nameOf(proof.person_id)} sent this in. ${proof.points} points, waiting for approval.`
    if (status === 'approved')
      return `${nameOf(proof.decided_by_id)} approved this. ${proof.points} points for ${nameOf(proof.person_id)}.`
    if (!canAdd) return 'This was never sent in.'
    if (!proof?.before)
      return 'Take the before photo, then go and clean. It will be here when you get back.'
    if (!proof.after) return 'Before photo saved. Come back with the after photo when you are done.'
    return `Both photos are in. Points go to you, ${me.name}.`
  }

  return (
    <Dialog title={chore.title} onClose={onClose}>
      <form onSubmit={submit}>
        {status === 'returned' && (
          <p className="reason">
            <b>{nameOf(proof.decided_by_id)} sent this back:</b> {proof.note}
          </p>
        )}
        <div className="shots">
          {SLOTS.map(({ slot, label, add }) => (
            <figure key={slot} className={proof?.[slot] ? 'shot' : 'shot blank'}>
              {proof?.[slot] && (
                <a href={photoUrl(proof[slot])} target="_blank" rel="noreferrer" title="Open full size">
                  <img src={photoUrl(proof[slot])} alt={`${label}: ${chore.title}`} />
                </a>
              )}
              <figcaption>{label}</figcaption>
              {canAdd && (
                <label className="pick">
                  <input
                    type="file"
                    accept="image/*"
                    disabled={busy !== ''}
                    aria-label={proof?.[slot] ? `Change the ${slot} photo` : add}
                    onChange={(e) => pick(slot, e.target)}
                  />
                  <span>{busy === slot ? 'Saving…' : proof?.[slot] ? 'Change' : 'Add photo'}</span>
                </label>
              )}
            </figure>
          ))}
        </div>

        <p role="status">{message()}</p>
        {canCheck && note !== null && (
          <label>
            What needs fixing
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              maxLength={300}
              autoFocus
              required
            />
          </label>
        )}
        {error && <p className="error" role="alert">{error}</p>}

        {canAdd && ready && (
          <button className="button" disabled={busy !== ''}>
            Send in for {proof.points} points
          </button>
        )}
        {canCheck && (
          <footer>
            <button className="button" disabled={busy !== ''}>
              {note === null ? `Approve ${proof.points} points` : 'Send back'}
            </button>
            <button
              type="button"
              className="quiet"
              disabled={busy !== ''}
              onClick={() => setNote(note === null ? '' : null)}
            >
              {note === null ? 'Send back' : 'Never mind'}
            </button>
          </footer>
        )}
      </form>
    </Dialog>
  )
}
