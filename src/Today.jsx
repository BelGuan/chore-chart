import Magnet from './Magnet.jsx'

export default function Today({ now, chores, people, onOpen }) {
  const total = chores.reduce((sum, c) => sum + c.points, 0)
  const nameOf = (id) => people.find((p) => p.id === id)?.name ?? 'Anyone'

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
                <button className="line" onClick={() => onOpen(c)}>
                  <Magnet people={people} personId={c.person_id} />
                  <span>
                    {c.title}
                    <small>{nameOf(c.person_id)}</small>
                  </span>
                  <b>{c.points}</b>
                </button>
              </li>
            ))}
          </ul>
          <p className="total">
            <span>Up for grabs</span>
            <b>{total} points</b>
          </p>
        </>
      )}
    </section>
  )
}
