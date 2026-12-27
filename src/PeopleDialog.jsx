import { useState } from 'react'
import { deletePerson, savePerson } from './api.js'
import Dialog from './Dialog.jsx'
import Magnet from './Magnet.jsx'

function PersonRow({ person, people, run }) {
  const [name, setName] = useState(person.name)
  const [sure, setSure] = useState(false)
  const changed = name.trim() !== person.name

  return (
    <form
      className="person"
      onSubmit={(e) => {
        e.preventDefault()
        run(() => savePerson({ id: person.id, name }))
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
      {changed ? (
        <button className="quiet">Save</button>
      ) : (
        <button
          type="button"
          className="quiet danger"
          onClick={() => (sure ? run(() => deletePerson(person.id)) : setSure(true))}
        >
          {sure ? 'Sure?' : 'Remove'}
        </button>
      )}
    </form>
  )
}

export default function PeopleDialog({ people, onClose, onSaved }) {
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
    if (await run(() => savePerson({ name }))) setName('')
  }

  return (
    <Dialog title="Who lives here" onClose={onClose}>
      {people.map((p) => (
        <PersonRow key={`${p.id}-${p.name}`} person={p} people={people} run={run} />
      ))}
      <form className="person" onSubmit={add}>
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
      </form>
      {error && <p className="error" role="alert">{error}</p>}
      <p className="hint">If you remove someone, their chores stay on the chart for anyone to do.</p>
    </Dialog>
  )
}
