import Magnet from './Magnet.jsx'

// A small note listing photos someone has to act on: ones to check, or ones sent back.
export default function ProofNote({ title, proofs, people, onOpen }) {
  if (proofs.length === 0) return null
  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'Someone'

  return (
    <section className="paper note action" aria-label={title}>
      <h2>{title}</h2>
      <ul>
        {proofs.map((p) => (
          <li key={p.id}>
            <button className="line" onClick={() => onOpen(p)}>
              <Magnet people={people} personId={p.person_id} />
              <span>
                {p.title}
                <small>
                  {nameOf(p.person_id)},{' '}
                  {new Date(`${p.day}T00:00`).toLocaleDateString('en-CA', {
                    weekday: 'short',
                    month: 'short',
                    day: 'numeric',
                  })}
                </small>
              </span>
              <b>{p.points}</b>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}
