import { useEffect, useState } from 'react'
import { enterCode, getNames, signIn } from './api.js'
import Magnet from './Magnet.jsx'

export default function SignIn({ onSignedIn }) {
  const [people, setPeople] = useState([])
  const [needsCode, setNeedsCode] = useState(false)
  const [person, setPerson] = useState(null)
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    loadNames().catch((e) => setError(e.message))
  }, [])

  async function loadNames() {
    try {
      setPeople(await getNames())
      setNeedsCode(false)
    } catch (e) {
      if (e.status !== 401) throw e
      setNeedsCode(true) // this device hasn't typed the household code yet
    }
  }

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

  if (needsCode) return <HouseholdCode onEntered={loadNames} />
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

function HouseholdCode({ onEntered }) {
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await enterCode(code)
      await onEntered()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <main className="fridge">
      <h1>Chore chart</h1>
      <section className="paper signin">
        <form onSubmit={submit}>
          <label>
            Household code
            <input
              className="code"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              autoCapitalize="none"
              autoComplete="off"
              autoCorrect="off"
              spellCheck={false}
              maxLength={200}
              autoFocus
              required
            />
          </label>
          <p className="hint">
            Ask someone you live with. You only need it once on this phone or computer.
          </p>
          <button className="button" disabled={busy}>Continue</button>
        </form>
        {error && <p className="error" role="alert">{error}</p>}
      </section>
    </main>
  )
}
