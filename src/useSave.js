import { useState } from 'react'

// Runs something that saves, and keeps track of "busy" and any error message.
// run() gives back true if it worked.
export function useSave() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
      return true
    } catch (e) {
      setError(e.message)
      return false
    } finally {
      setBusy(false)
    }
  }
  return { busy, error, setError, run }
}
