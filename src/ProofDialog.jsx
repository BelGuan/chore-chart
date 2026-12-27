import { useState } from 'react'
import { photoUrl, sendProof, uploadPhoto } from './api.js'
import Dialog from './Dialog.jsx'
import { shrink } from './shrink.js'

const SLOTS = [
  { slot: 'before', label: 'Before', add: 'Add the before photo' },
  { slot: 'after', label: 'After', add: 'Add the after photo' },
]

export default function ProofDialog({ chore, day, proof, people, canAdd, onClose, onSaved }) {
  const [personId, setPersonId] = useState(proof?.person_id ?? chore.person_id ?? '')
  const [uploading, setUploading] = useState(null)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const busy = sending || uploading !== null
  const sent = proof != null && proof.status !== 'started'
  const open = canAdd && !sent

  async function pick(slot, input) {
    const file = input.files[0]
    input.value = '' // lets the same photo be picked again after an error
    if (!file) return
    setUploading(slot)
    setError('')
    try {
      await uploadPhoto(chore.id, day, slot, await shrink(file))
      await onSaved()
    } catch (e) {
      setError(e.message)
    }
    setUploading(null)
  }

  async function send(e) {
    e.preventDefault()
    setSending(true)
    setError('')
    try {
      await sendProof(chore.id, day, Number(personId))
      await onSaved()
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'Someone'
  const hint = !proof?.before
    ? 'Take the before photo, then go and clean. It will be here when you get back.'
    : !proof.after
      ? 'Before photo saved. Come back with the after photo when you are done.'
      : 'Both photos are in. Check them, then send.'

  return (
    <Dialog title={chore.title} onClose={onClose}>
      <form onSubmit={send}>
        <div className="shots">
          {SLOTS.map(({ slot, label, add }) => (
            <figure key={slot} className={proof?.[slot] ? 'shot' : 'shot blank'}>
              {proof?.[slot] && (
                <img src={photoUrl(proof[slot])} alt={`${label}: ${chore.title}`} />
              )}
              <figcaption>{label}</figcaption>
              {open && (
                <label className="pick">
                  <input
                    type="file"
                    accept="image/*"
                    disabled={busy}
                    aria-label={proof?.[slot] ? `Change the ${slot} photo` : add}
                    onChange={(e) => pick(slot, e.target)}
                  />
                  <span>
                    {uploading === slot ? 'Saving…' : proof?.[slot] ? 'Change' : 'Add photo'}
                  </span>
                </label>
              )}
            </figure>
          ))}
        </div>

        {open ? (
          <>
            <p role="status">{hint}</p>
            {proof?.before && proof.after && (
              <label>
                Who did it
                <select value={personId} onChange={(e) => setPersonId(e.target.value)} required>
                  <option value="" disabled>Choose a name</option>
                  {people.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </label>
            )}
            {error && <p className="error" role="alert">{error}</p>}
            {proof?.before && proof.after && (
              <button className="button" disabled={busy}>
                {sending ? 'Sending…' : `Send in for ${chore.points} points`}
              </button>
            )}
          </>
        ) : (
          <p role="status">
            {sent
              ? `${nameOf(proof.person_id)} sent this in. ${proof.points} points, waiting for approval.`
              : 'This was never sent in.'}
          </p>
        )}
      </form>
    </Dialog>
  )
}
