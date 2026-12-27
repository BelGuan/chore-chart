import { useEffect, useState } from 'react'
import { getNames, signIn } from './api.js'
import Magnet from './Magnet.jsx'

export default function SignIn({ onSignedIn }) {
  const [people, setPeople] = useState([])
  const [person, setPerson] = useState(null)
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getNames().then(setPeople).catch((e) => setError(e.message))
  }, [])

  function choose(p) {
    setPerson(p)
    setPin('')
    setError('')
  }

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await signIn(person, pin)
      await onSignedIn()
    } catch (err) {
      setError(err.message)
      setPin('')
      setBusy(false)
    }
  }

  return (
    <main className="fridge">
      <h1>Chore chart</h1>
      <section className="paper signin">
        <h2>Who are you?</h2>
        <ul>
          {people.map((p) => (
            <li key={p.id}>
              <button className="line" aria-pressed={person?.id === p.id} onClick={() => choose(p)}>
                <Magnet people={people} personId={p.id} size={22} />
                <span>{p.name}</span>
              </button>
            </li>
          ))}
        </ul>
        {person && (
          <form onSubmit={submit} key={person.id}>
            <label>
              {person.has_pin ? 'Your PIN' : 'Choose a PIN'}
              <input
                // A new PIN is shown while you type it, so you can see any slip.
                type={person.has_pin ? 'password' : 'text'}
                inputMode="numeric"
                autoComplete={person.has_pin ? 'current-password' : 'new-password'}
                pattern="[0-9]{4,8}"
                title="4 to 8 digits"
                maxLength={8}
                value={pin}
                onChange={(e) => setPin(e.target.value)}
                autoFocus
                required
              />
            </label>
            {!person.has_pin && (
              <p className="hint">4 to 8 digits. You need it each time you sign in on a new phone.</p>
            )}
            <button className="button" disabled={busy}>
              {person.has_pin ? 'Sign in' : 'Save PIN and sign in'}
            </button>
          </form>
        )}
        {error && <p className="error" role="alert">{error}</p>}
      </section>
    </main>
  )
}
