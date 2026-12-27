import { useState } from 'react'
import { approveProof, photoUrl, sendBack, sendProof, uploadPhoto } from './api.js'
import Dialog from './Dialog.jsx'
import { shrink } from './shrink.js'

// One window for three jobs: adding a photo, checking someone else's, or just looking.
export default function ProofDialog({ chore, day, proof, people, me, canStart, onClose, onSaved }) {
  const [busy, setBusy] = useState('') // what is being saved: "photo" or "form"
  const [error, setError] = useState('')
  const [note, setNote] = useState(null) // text once "Send back" is tapped

  const status = proof?.status ?? 'started'
  const mine = proof?.person_id === me.id
  const canAdd = status === 'started' ? canStart : status === 'returned' && mine
  const canCheck = status === 'waiting' && me.is_admin && !mine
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

  function pick(input) {
    const file = input.files[0]
    input.value = '' // lets the same photo be picked again after an error
    if (file) run('photo', async () => uploadPhoto(chore.id, day, await shrink(file)))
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
        ? 'Change the photo if you need to, then send it in again.'
        : `Sent back to ${nameOf(proof.person_id)}.`
    if (status === 'waiting')
      return canCheck
        ? `${nameOf(proof.person_id)} did this for ${proof.points} points.`
        : `${nameOf(proof.person_id)} sent this in. ${proof.points} points, waiting for approval.`
    if (status === 'approved')
      return `${nameOf(proof.decided_by_id)} approved this. ${proof.points} points for ${nameOf(proof.person_id)}.`
    if (!canAdd) return 'This was never sent in.'
    if (!proof?.photo) return 'When you’re done, add a photo of the result.'
    return 'Looks good? Send it in.'
  }

  return (
    <Dialog title={chore.title} onClose={onClose}>
      <form onSubmit={submit}>
        {status === 'returned' && (
          <p className="reason">
            <b>{nameOf(proof.decided_by_id)} sent this back:</b> {proof.note}
          </p>
        )}
        {proof?.photo && (
          <a className="shot" href={photoUrl(proof.photo)} target="_blank" rel="noreferrer" title="Open full size">
            <img src={photoUrl(proof.photo)} alt={`Result: ${chore.title}`} />
          </a>
        )}
        {canAdd && (
          <label className={proof?.photo ? 'pick' : 'pick first'}>
            <input
              type="file"
              accept="image/*"
              disabled={busy !== ''}
              onChange={(e) => pick(e.target)}
            />
            <span>
              {busy === 'photo' ? 'Saving…' : proof?.photo ? 'Change photo' : 'Take or choose a photo'}
            </span>
          </label>
        )}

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

        {canAdd && proof?.photo && (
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
