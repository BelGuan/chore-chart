// Every call to the backend goes through here.
async function send(method, path, body) {
  let res
  const isForm = body instanceof FormData // photos; everything else is JSON
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: body && !isForm ? { 'Content-Type': 'application/json' } : undefined,
      body: isForm ? body : body && JSON.stringify(body),
    })
  } catch {
    throw new Error("Can't reach the chore chart. Check your connection and try again.")
  }
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}))
    throw new Error(
      typeof detail === 'string' ? detail : "That didn't save. Check the details and try again.",
    )
  }
  return res.status === 204 ? null : res.json()
}

export const getBoard = (monday) => send('GET', `/board?start=${monday}`)
export const saveChore = ({ id, ...chore }) =>
  id ? send('PUT', `/chores/${id}`, chore) : send('POST', '/chores', chore)
export const deleteChore = (id) => send('DELETE', `/chores/${id}`)
export const savePerson = ({ id, name }) =>
  id ? send('PUT', `/people/${id}`, { name }) : send('POST', '/people', { name })
export const deletePerson = (id) => send('DELETE', `/people/${id}`)

export function uploadPhoto(choreId, day, slot, blob) {
  const form = new FormData()
  form.append('photo', blob, `${slot}.jpg`)
  return send('PUT', `/chores/${choreId}/proof/${day}/${slot}`, form)
}
export const sendProof = (choreId, day, personId) =>
  send('POST', `/chores/${choreId}/proof/${day}/send`, { person_id: personId })
export const photoUrl = (name) => `/api/photos/${name}`
