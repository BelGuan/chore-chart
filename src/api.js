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
    const error = new Error(
      typeof detail === 'string' ? detail : "That didn't save. Check the details and try again.",
    )
    error.status = res.status // 401 means "not signed in"
    throw error
  }
  return res.status === 204 ? null : res.json()
}

export const getBoard = (monday) => send('GET', `/board?start=${monday}`)
export const saveChore = ({ id, ...chore }) =>
  id ? send('PUT', `/chores/${id}`, chore) : send('POST', '/chores', chore)
export const deleteChore = (id) => send('DELETE', `/chores/${id}`)
export const savePerson = ({ id, name, is_admin }) =>
  id
    ? send('PUT', `/people/${id}`, { name, is_admin })
    : send('POST', '/people', { name, is_admin })
export const resetPin = (id) => send('DELETE', `/people/${id}/pin`)
export const deletePerson = (id) => send('DELETE', `/people/${id}`)

export function uploadPhoto(choreId, day, blob) {
  const form = new FormData()
  form.append('photo', blob, 'photo.jpg')
  return send('PUT', `/chores/${choreId}/proof/${day}/photo`, form)
}
export const sendProof = (choreId, day) => send('POST', `/chores/${choreId}/proof/${day}/send`)
export const approveProof = (id) => send('POST', `/proofs/${id}/approve`)
export const sendBack = (id, note) => send('POST', `/proofs/${id}/return`, { note })
export const getHistory = () => send('GET', '/history')
export const photoUrl = (name) => `/api/photos/${name}`

export const enterCode = (code) => send('POST', '/household', { code })
export const getNames = () => send('GET', '/signin')
export const signIn = (person, pin) =>
  send('POST', '/signin', { person_id: person.id, pin, choosing: !person.has_pin })
export const signOut = () => send('POST', '/signout')

export const saveReward = ({ id, ...reward }) =>
  id ? send('PUT', `/rewards/${id}`, reward) : send('POST', '/rewards', reward)
export const deleteReward = (id) => send('DELETE', `/rewards/${id}`)
export const redeemReward = ({ id, cost }) => send('POST', `/rewards/${id}/redeem`, { cost })
// result is "given" or "cancelled"
export const settlePurchase = (id, result) => send('POST', `/purchases/${id}/${result}`)
export const deleteMyRewards = () => send('DELETE', '/rewards')

export const saveIdea = ({ id, ...idea }) =>
  id ? send('PUT', `/ideas/${id}`, idea) : send('POST', '/ideas', idea)
export const deleteIdea = (id) => send('DELETE', `/ideas/${id}`)
export const deleteAllIdeas = () => send('DELETE', '/ideas')
export const addStarterIdeas = () => send('POST', '/ideas/starter')
export const offerIdeas = (ideas) =>
  send('POST', '/ideas/offer', ideas.map(({ id, cost }) => ({ id, cost })))
