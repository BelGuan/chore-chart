import Magnet from './Magnet.jsx'

export default function Today({ now, chores, people, proofOf, onOpen }) {
  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'Anyone'
  const statusOf = (c) => proofOf(c)?.status
  const isSent = (c) => ['waiting', 'approved'].includes(statusOf(c))
  const add = (list, points) => list.reduce((sum, c) => sum + points(c), 0)
  const left = add(chores.filter((c) => !isSent(c)), (c) => c.points)
  const waiting = add(chores.filter((c) => statusOf(c) === 'waiting'), (c) => proofOf(c).points)

  function progress(c) {
    const proof = proofOf(c)
    if (!proof) return 'Add photos'
    if (proof.status === 'approved') return 'Approved'
    if (proof.status === 'waiting') return 'Waiting for approval'
    if (proof.status === 'returned') return 'Sent back'
    if (proof.before && proof.after) return 'Ready to send'
    return proof.before ? 'Needs the after photo' : 'Needs the before photo'
  }

  return (
    <section className="paper note" aria-labelledby="today">
      <h2 id="today">Today</h2>
      <p className="date">
        {now.toLocaleDateString('en-CA', { weekday: 'long', month: 'long', day: 'numeric' })}
      </p>
      {chores.length === 0 ? (
        <p>Nothing on the chart today. Enjoy it.</p>
      ) : (
        <>
          <ul>
            {chores.map((c) => (
              <li key={c.id}>
                <button className={isSent(c) ? 'line sent' : 'line'} onClick={() => onOpen(c)}>
                  <Magnet people={people} personId={proofOf(c)?.person_id ?? c.person_id} />
                  <span>
                    {c.title}
                    <small>{nameOf(proofOf(c)?.person_id ?? c.person_id)}</small>
                    <small className="step">{progress(c)}</small>
                  </span>
                  <b>{proofOf(c)?.points ?? c.points}</b>
                </button>
              </li>
            ))}
          </ul>
          <p className="total">
            <span>Up for grabs</span>
            <b>{left} points</b>
          </p>
          {waiting > 0 && (
            <p className="total waiting">
              <span>Waiting for approval</span>
              <b>{waiting} points</b>
            </p>
          )}
        </>
      )}
    </section>
  )
}
