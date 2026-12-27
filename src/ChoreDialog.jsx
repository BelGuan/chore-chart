import { useState } from 'react'
import { deleteChore, saveChore } from './api.js'
import Dialog from './Dialog.jsx'
import { DAYS, REPEATS, dayName, isoDay } from './week.js'

function inWords({ repeat, first_day }) {
  if (repeat === 'biweekly') return `Every second ${dayName(first_day, { weekday: 'long' })} from then on.`
  const date = Number(first_day.slice(8))
  return date > 28
    ? `Every month on day ${date}, or the last day of shorter months.`
    : `Every month on day ${date}.`
}

export default function ChoreDialog({ chore, people, me, onClose, onSaved }) {
  const [form, setForm] = useState(chore)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [sure, setSure] = useState(false)
  const set = (changes) => setForm((f) => ({ ...f, ...changes }))

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
      await onSaved()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  function submit(e) {
    e.preventDefault()
    if (form.repeat === 'weekly' && form.days.length === 0) return setError('Pick at least one day.')
    run(() => saveChore({ ...form, points: Number(form.points) }))
  }

  const forWhom =
    chore.person_id === me.id ? 'you' : (people.find((p) => p.id === chore.person_id)?.name ?? 'anyone')
  const title = chore.id ? 'Edit chore' : `New chore for ${forWhom}`

  const toggleDay = (i) =>
    set({ days: form.days.includes(i) ? form.days.filter((d) => d !== i) : [...form.days, i] })

  return (
    <Dialog title={title} onClose={onClose}>
      <form onSubmit={submit}>
        <label>
          What needs doing
          <input
            value={form.title}
            onChange={(e) => set({ title: e.target.value })}
            maxLength={80}
            required
          />
        </label>
        <div className="pair">
          {me.is_admin && chore.id && (
            <label>
              Who does it
              <select
                value={form.person_id ?? ''}
                onChange={(e) => set({ person_id: e.target.value ? Number(e.target.value) : null })}
              >
                {people.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
                <option value="">Anyone</option>
              </select>
            </label>
          )}
          <label>
            Points
            <input
              type="number"
              min="1"
              max="500"
              value={form.points}
              onChange={(e) => set({ points: e.target.value })}
              required
            />
          </label>
        </div>
        <label>
          How often
          <select
            value={form.repeat}
            onChange={(e) =>
              set({ repeat: e.target.value, first_day: form.first_day ?? isoDay(new Date()) })
            }
          >
            {Object.entries(REPEATS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
        {form.repeat !== 'weekly' && (
          <label>
            First time
            <input
              type="date"
              value={form.first_day ?? ''}
              onChange={(e) => set({ first_day: e.target.value || null })}
              required
            />
            {form.first_day && <small>{inWords(form)}</small>}
          </label>
        )}
        {form.repeat === 'weekly' && <fieldset>
          <legend>On</legend>
          <div className="days">
            {DAYS.map((day, i) => (
              <label key={day}>
                <input
                  type="checkbox"
                  checked={form.days.includes(i)}
                  onChange={() => toggleDay(i)}
                  aria-label={day}
                />
                <span>{day.slice(0, 3)}</span>
              </label>
            ))}
          </div>
        </fieldset>}
        {error && <p className="error" role="alert">{error}</p>}
        <footer>
          <button className="button" disabled={busy}>Save chore</button>
          {chore.id && (
            <button
              type="button"
              className="quiet danger"
              disabled={busy}
              onClick={() => (sure ? run(() => deleteChore(chore.id)) : setSure(true))}
            >
              {sure ? 'Yes, delete it' : 'Delete chore'}
            </button>
          )}
        </footer>
      </form>
    </Dialog>
  )
}
