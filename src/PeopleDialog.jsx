import { useState } from 'react'
import { deletePerson, resetPin, savePerson } from './api.js'
import Dialog from './Dialog.jsx'
import Magnet from './Magnet.jsx'

function PersonRow({ person, people, me, run }) {
  const [name, setName] = useState(person.name)
  const [sure, setSure] = useState('') // which button was tapped once
  const changed = name.trim() !== person.name

  if (!me.is_admin && person.id !== me.id) {
    return (
      <li className="person">
        <Magnet people={people} personId={person.id} size={22} />
        <span>
          {person.name}
          {person.is_admin && <small>Admin</small>}
        </span>
      </li>
    )
  }

  const confirm = (what, action) => () => (sure === what ? run(action) : setSure(what))

  return (
    <li>
      <form
        className="person"
        onSubmit={(e) => {
          e.preventDefault()
          run(() => savePerson({ ...person, name }))
        }}
      >
        <Magnet people={people} personId={person.id} size={22} />
        <input
          aria-label={`Name for ${person.name}`}
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={40}
          required
        />
        <button className="quiet" disabled={!changed}>Save</button>
      </form>
      {me.is_admin && <div className="person-options">
        <label className="check">
          <input
            type="checkbox"
            checked={person.is_admin}
            onChange={(e) => run(() => savePerson({ ...person, is_admin: e.target.checked }))}
          />
          Admin
        </label>
        {person.has_pin && person.id !== me.id && (
          <button className="quiet" onClick={confirm('pin', () => resetPin(person.id))}>
            {sure === 'pin' ? 'Yes, reset it' : 'Reset PIN'}
          </button>
        )}
        {person.id !== me.id && (
          <button className="quiet danger" onClick={confirm('remove', () => deletePerson(person.id))}>
            {sure === 'remove' ? 'Yes, remove' : 'Remove'}
          </button>
        )}
      </div>}
    </li>
  )
}

export default function PeopleDialog({ people, me, onClose, onSaved }) {
  const [name, setName] = useState('')
  const [error, setError] = useState('')

  async function run(action) {
    setError('')
    try {
      await action()
      await onSaved()
      return true
    } catch (e) {
      setError(e.message)
      return false
    }
  }

  async function add(e) {
    e.preventDefault()
    if (await run(() => savePerson({ name, is_admin: false }))) setName('')
  }

  return (
    <Dialog title="Who lives here" onClose={onClose}>
      <ul className="people">
        {people.map((p) => (
          <PersonRow key={`${p.id}-${p.name}-${p.has_pin}`} person={p} people={people} me={me} run={run} />
        ))}
      </ul>
      {me.is_admin && <form className="person" onSubmit={add}>
        <Magnet people={[]} size={22} />
        <input
          aria-label="New person's name"
          placeholder="Name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={40}
          required
        />
        <button className="quiet">Add</button>
      </form>}
      {error && <p className="error" role="alert">{error}</p>}
      <p className="hint">
        {me.is_admin
          ? 'Admins give chores to other people, check photos and manage this list. They can’t approve their own chores. If you remove someone, their points go too, and their chores stay for anyone to do.'
          : 'You can change your own name. An admin can add or remove people.'}
      </p>
    </Dialog>
  )
}
